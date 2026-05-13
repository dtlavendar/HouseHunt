"""HUD Fair Market Rents ingestion.

Pulls the current FMR dataset from the HUD User public API and upserts a row
into `price_comparables` for each (zip, listing_type=rent, bedrooms) combination.

API docs: https://www.huduser.gov/portal/dataset/fmr-api.html
Endpoint: https://www.huduser.gov/hudapi/public/fmr/data/{entityid}
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from typing import Iterable

import httpx
from sqlalchemy import text

from pipeline.common import db_session, get_logger


log = get_logger("hud_fmr")

HUD_BASE = "https://www.huduser.gov/hudapi/public/fmr/data"
HUD_STATES_URL = "https://www.huduser.gov/hudapi/public/fmr/listStates"

# Bedroom column in the HUD response → bedroom count for our schema
BEDROOM_FIELDS = {
    "Efficiency": 0,
    "One-Bedroom": 1,
    "Two-Bedroom": 2,
    "Three-Bedroom": 3,
    "Four-Bedroom": 4,
}


@dataclass
class FmrRow:
    zip: str
    bedrooms: int
    median_price_cents: int  # monthly rent

    def __post_init__(self) -> None:
        # Ensure 5-digit zip (HUD sometimes returns ints)
        self.zip = str(self.zip).zfill(5)


def _headers(api_key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_key}"}


def _states(client: httpx.Client, api_key: str) -> list[str]:
    r = client.get(HUD_STATES_URL, headers=_headers(api_key), timeout=30.0)
    r.raise_for_status()
    return [s["state_code"] for s in r.json().get("data", [])]


def _state_data(client: httpx.Client, api_key: str, state: str) -> dict:
    r = client.get(f"{HUD_BASE}/{state}", headers=_headers(api_key), timeout=60.0)
    r.raise_for_status()
    return r.json().get("data", {})


def parse_rows(state_payload: dict) -> Iterable[FmrRow]:
    """Yield FmrRow per zip × bedroom from a HUD state payload."""
    for area in state_payload.get("counties", []) + state_payload.get("metroareas", []):
        zip_codes: list[str] = area.get("zip_code") or []
        for label, beds in BEDROOM_FIELDS.items():
            dollars = area.get(label.lower().replace("-", "_"))  # e.g. "two_bedroom"
            if dollars in (None, ""):
                continue
            try:
                cents = int(round(float(dollars) * 100))
            except (TypeError, ValueError):
                continue
            for z in zip_codes:
                yield FmrRow(zip=z, bedrooms=beds, median_price_cents=cents)


def upsert_rows(rows: Iterable[FmrRow]) -> tuple[int, int]:
    """Upsert rows. Returns (inserted_or_updated, errors)."""
    inserted = 0
    errors = 0
    with db_session() as db:
        for row in rows:
            try:
                db.execute(
                    text(
                        """
                        INSERT INTO price_comparables (zip, listing_type, bedrooms, median_price, sample_size, computed_at)
                        VALUES (:zip, 'rent', :beds, :median, NULL, NOW())
                        ON CONFLICT (zip, listing_type, bedrooms) DO UPDATE
                        SET median_price = EXCLUDED.median_price,
                            computed_at = NOW()
                        """
                    ),
                    {"zip": row.zip, "beds": row.bedrooms, "median": row.median_price_cents},
                )
                inserted += 1
            except Exception as e:
                log.exception("Failed to upsert row for zip=%s beds=%s: %s", row.zip, row.bedrooms, e)
                errors += 1
    return inserted, errors


def main() -> int:
    api_key = os.getenv("HUD_API_KEY", "")
    if not api_key:
        log.error("HUD_API_KEY not set. Register at https://www.huduser.gov/")
        return 1

    fetched = 0
    inserted = 0
    errors = 0

    with httpx.Client() as client:
        try:
            states = _states(client, api_key)
        except Exception as e:
            log.exception("Failed to list states: %s", e)
            return 1

        for state in states:
            try:
                payload = _state_data(client, api_key, state)
                rows = list(parse_rows(payload))
                fetched += len(rows)
                ins, err = upsert_rows(rows)
                inserted += ins
                errors += err
                log.info("state=%s rows=%d inserted=%d errors=%d", state, len(rows), ins, err)
            except Exception as e:
                log.exception("Failed state=%s: %s", state, e)
                errors += 1

    log.info("HUD ingest complete: fetched=%d upserted=%d errors=%d", fetched, inserted, errors)
    return 0 if errors == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
