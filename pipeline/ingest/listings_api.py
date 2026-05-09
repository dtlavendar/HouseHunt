"""Realtor / Realty in US listings ingestion via RapidAPI.

Field mapping (RapidAPI "Realty in US" v2):
  external_id   <- listing_id
  source        <- "realty_in_us"
  listing_type  <- "rent" | "sale" depending on endpoint
  title         <- description.name | f"{beds}BR in {city}"
  description   <- description.text
  address_raw   <- f"{location.address.line}, {city}, {state} {zip}"
  city          <- location.address.city
  state         <- location.address.state_code
  zip           <- location.address.postal_code
  lat / lng     <- location.address.coordinate.{lat,lon}
  price         <- list_price (sale) or list_price (rent), converted to cents
  bedrooms      <- description.beds
  bathrooms     <- description.baths
  sqft          <- description.sqft
  amenities     <- { pets: tags has 'pets', parking: tags has 'parking', laundry: tags has 'laundry' }
  photos        <- photos[].href
  contact_method<- href (URL to original listing)
  expires_at    <- NOW() + 72 hours
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Iterable

import httpx
from sqlalchemy import text

from pipeline.common import db_session, get_logger, repo_root


log = get_logger("listings_api")

DEFAULT_HOST = "realty-in-us.p.rapidapi.com"
RENT_ENDPOINT = "/properties/v3/list"  # provider may differ; document choice in docs/data-sources.md
RATE_LIMIT_DELAY_S = 1.2


def _headers() -> dict[str, str]:
    api_key = os.getenv("LISTINGS_API_KEY", "")
    host = os.getenv("LISTINGS_API_HOST", DEFAULT_HOST)
    return {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": host,
        "Content-Type": "application/json",
    }


def load_targets(path: Path) -> list[dict]:
    with path.open() as f:
        return json.load(f)


def _to_cents(price: float | int | None) -> int | None:
    if price is None:
        return None
    try:
        return int(round(float(price) * 100))
    except (TypeError, ValueError):
        return None


def _amenities(tags: list[str] | None) -> dict[str, bool]:
    tags = [t.lower() for t in (tags or [])]
    return {
        "pets": any("pet" in t for t in tags),
        "parking": any("parking" in t or "garage" in t for t in tags),
        "laundry": any("laundry" in t or "washer" in t for t in tags),
    }


def map_listing(raw: dict, listing_type: str) -> dict | None:
    """Map a single API listing to a dict matching the listings table."""
    try:
        loc = raw.get("location", {}) or {}
        addr = loc.get("address", {}) or {}
        coord = addr.get("coordinate", {}) or {}
        desc = raw.get("description", {}) or {}
        photos = [p.get("href") for p in (raw.get("photos") or []) if p.get("href")]

        external_id = raw.get("listing_id") or raw.get("property_id")
        if not external_id:
            return None

        zip_code = addr.get("postal_code")
        city = addr.get("city")
        state = addr.get("state_code")
        if not (zip_code and city and state):
            return None

        price = _to_cents(raw.get("list_price"))
        if price is None:
            return None

        return {
            "external_id": str(external_id),
            "source": "realty_in_us",
            "listing_type": listing_type,
            "title": desc.get("name") or f"{desc.get('beds') or '?'}BR in {city}",
            "description": desc.get("text"),
            "address_raw": f"{addr.get('line', '')}, {city}, {state} {zip_code}".strip(", "),
            "street": addr.get("line"),
            "city": city,
            "state": state,
            "zip": zip_code,
            "lat": coord.get("lat"),
            "lng": coord.get("lon"),
            "price": price,
            "bedrooms": desc.get("beds"),
            "bathrooms": desc.get("baths"),
            "sqft": desc.get("sqft"),
            "amenities": _amenities(raw.get("tags")),
            "photos": photos,
            "contact_method": raw.get("href"),
        }
    except Exception as e:
        log.warning("map_listing failed: %s", e)
        return None


def fetch_for_target(client: httpx.Client, target: dict, listing_type: str) -> list[dict]:
    """Fetch one page of listings for a target city / zip."""
    body = {
        "limit": 50,
        "offset": 0,
        "status": ["for_rent"] if listing_type == "rent" else ["for_sale"],
        "sort": {"direction": "desc", "field": "list_date"},
    }
    if "city" in target and "state" in target:
        body["query"] = {"city": target["city"], "state_code": target["state"]}
    elif "zip" in target:
        body["query"] = {"postal_code": target["zip"]}

    host = os.getenv("LISTINGS_API_HOST", DEFAULT_HOST)
    url = f"https://{host}{RENT_ENDPOINT}"
    r = client.post(url, headers=_headers(), json=body, timeout=30.0)
    r.raise_for_status()
    data = r.json()
    return data.get("data", {}).get("home_search", {}).get("results", []) or []


def upsert_listings(rows: Iterable[dict]) -> tuple[int, int, int]:
    """Returns (new, updated, errors)."""
    new = updated = errors = 0
    with db_session() as db:
        for r in rows:
            try:
                # Use ON CONFLICT against (external_id, source) — see migration.
                stmt = text(
                    """
                    INSERT INTO listings (
                        external_id, source, listing_type, title, description, address_raw,
                        street, city, state, zip, lat, lng, location, price, bedrooms,
                        bathrooms, sqft, amenities, photos, contact_method, is_active,
                        is_moderated, listed_at, expires_at
                    ) VALUES (
                        :external_id, :source, :listing_type, :title, :description, :address_raw,
                        :street, :city, :state, :zip, :lat, :lng,
                        CASE WHEN :lat IS NOT NULL AND :lng IS NOT NULL
                             THEN ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography
                             ELSE NULL END,
                        :price, :bedrooms, :bathrooms, :sqft,
                        CAST(:amenities AS JSONB), :photos, :contact_method,
                        TRUE, TRUE, NOW(), NOW() + INTERVAL '72 hours'
                    )
                    ON CONFLICT (external_id, source) DO UPDATE
                    SET price = EXCLUDED.price,
                        bedrooms = EXCLUDED.bedrooms,
                        bathrooms = EXCLUDED.bathrooms,
                        sqft = EXCLUDED.sqft,
                        amenities = EXCLUDED.amenities,
                        photos = EXCLUDED.photos,
                        expires_at = NOW() + INTERVAL '72 hours',
                        is_active = TRUE
                    RETURNING (xmax = 0) AS inserted
                    """
                )
                params = dict(r)
                params["amenities"] = json.dumps(r.get("amenities") or {})
                params["photos"] = r.get("photos") or []
                res = db.execute(stmt, params).first()
                if res and res.inserted:
                    new += 1
                else:
                    updated += 1
            except Exception as e:
                log.warning("Upsert failed for external_id=%s: %s", r.get("external_id"), e)
                errors += 1
    return new, updated, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cities", nargs="*", help='List like "Austin, TX" "Chicago, IL"')
    parser.add_argument(
        "--targets-file",
        default=str(repo_root() / "pipeline" / "config" / "targets.json"),
    )
    args = parser.parse_args()

    if not os.getenv("LISTINGS_API_KEY"):
        log.error("LISTINGS_API_KEY not set")
        return 1

    if args.cities:
        targets = []
        for c in args.cities:
            parts = [p.strip() for p in c.split(",")]
            if len(parts) == 2:
                targets.append({"city": parts[0], "state": parts[1]})
    else:
        targets = load_targets(Path(args.targets_file))

    total_new = total_updated = total_errors = total_fetched = 0

    with httpx.Client() as client:
        for target in targets:
            label = target.get("city") or target.get("zip") or "?"
            for ltype in ("rent", "sale"):
                try:
                    raw_rows = fetch_for_target(client, target, ltype)
                    mapped = [m for r in raw_rows if (m := map_listing(r, ltype))]
                    new, upd, err = upsert_listings(mapped)
                    total_fetched += len(raw_rows)
                    total_new += new
                    total_updated += upd
                    total_errors += err
                    log.info(
                        "target=%s type=%s fetched=%d new=%d updated=%d errors=%d",
                        label, ltype, len(raw_rows), new, upd, err,
                    )
                except Exception as e:
                    log.exception("Failed target=%s type=%s: %s", label, ltype, e)
                    total_errors += 1
                time.sleep(RATE_LIMIT_DELAY_S)

    log.info(
        "Listings ingest complete: fetched=%d new=%d updated=%d errors=%d",
        total_fetched, total_new, total_updated, total_errors,
    )
    return 0 if total_errors == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
