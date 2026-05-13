"""Compute price scores for listings against the price_comparables table.

Score formula:
    price_score = ((listing.price - comparable.median_price) / comparable.median_price) * 100

Negative score = below market (deal). Score is capped at +/-100.

If fewer than 5 comparables exist for a zip, we widen the comparison to all
comparables for the same listing_type and bedroom count (a coarse "county
fallback" — production would use a true county lookup).

If no comparables exist at all, we leave price_score NULL.
"""
from __future__ import annotations

import sys

from pipeline.scoring.compute import MIN_COMPARABLES, compute_score


def main() -> int:
    from sqlalchemy import text

    from pipeline.common import db_session, get_logger

    log = get_logger("price_score")
    updated = nulls = widened = 0

    with db_session() as db:
        rows = db.execute(
            text(
                """
                SELECT id, zip, listing_type, bedrooms, price
                FROM listings
                WHERE is_active = TRUE
                  AND (price_score IS NULL OR price_score_at < NOW() - INTERVAL '24 hours')
                """
            )
        ).all()

        for row in rows:
            params = {
                "zip": row.zip,
                "ltype": row.listing_type,
                "beds": row.bedrooms,
            }

            zip_row = db.execute(
                text(
                    """
                    SELECT median_price, sample_size
                    FROM price_comparables
                    WHERE zip = :zip AND listing_type = :ltype AND bedrooms = :beds
                    ORDER BY computed_at DESC
                    LIMIT 1
                    """
                ),
                params,
            ).first()

            median = None
            if zip_row and zip_row.sample_size and zip_row.sample_size >= MIN_COMPARABLES:
                median = zip_row.median_price
            else:
                # Fallback: median across all comparables for this listing_type + bedrooms
                wider = db.execute(
                    text(
                        """
                        SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY median_price) AS median
                        FROM price_comparables
                        WHERE listing_type = :ltype AND bedrooms = :beds
                        """
                    ),
                    params,
                ).first()
                if wider and wider.median:
                    median = int(wider.median)
                    widened += 1
                    log.info("Widened comparison for listing=%s zip=%s", row.id, row.zip)

            if median is None:
                db.execute(
                    text(
                        "UPDATE listings SET price_score = NULL, price_score_at = NOW() WHERE id = :id"
                    ),
                    {"id": row.id},
                )
                nulls += 1
                continue

            score = compute_score(int(row.price), int(median))
            db.execute(
                text(
                    "UPDATE listings SET price_score = :score, price_score_at = NOW() WHERE id = :id"
                ),
                {"id": row.id, "score": score},
            )
            updated += 1

    log.info("Scoring complete: updated=%d widened=%d nulls=%d", updated, widened, nulls)
    return 0


if __name__ == "__main__":
    sys.exit(main())
