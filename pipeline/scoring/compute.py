"""Pure scoring math, isolated from database concerns for testability."""
from __future__ import annotations


MIN_COMPARABLES = 5
SCORE_CAP = 100.0


def _cap(score: float) -> float:
    return max(-SCORE_CAP, min(SCORE_CAP, round(score, 2)))


def compute_score(listing_price_cents: int, median_cents: int) -> float:
    """Return price score capped at +/-100.

    A negative score means the listing is below market (a deal).
    """
    if median_cents == 0:
        return 0.0
    return _cap(((listing_price_cents - median_cents) / median_cents) * 100.0)
