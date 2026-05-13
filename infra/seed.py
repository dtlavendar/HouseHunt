"""Seed script — inserts ~20 fake listings across 3 cities for local dev."""
from __future__ import annotations

import os
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Allow running as `python infra/seed.py` from repo root
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from sqlalchemy import text  # noqa: E402

from app.db import SessionLocal, engine  # noqa: E402
from app.models import Listing, PriceComparable  # noqa: E402


CITIES = [
    {"city": "Austin", "state": "TX", "zip": "78704", "lat": 30.245, "lng": -97.770},
    {"city": "Chicago", "state": "IL", "zip": "60614", "lat": 41.921, "lng": -87.648},
    {"city": "Seattle", "state": "WA", "zip": "98103", "lat": 47.671, "lng": -122.342},
]


def seed() -> None:
    db = SessionLocal()
    try:
        # Comparables: median rent in cents per zip / bedrooms.
        comparables = [
            {"zip": "78704", "bedrooms": 1, "median": 175000, "sample": 42},
            {"zip": "78704", "bedrooms": 2, "median": 235000, "sample": 38},
            {"zip": "60614", "bedrooms": 1, "median": 195000, "sample": 51},
            {"zip": "60614", "bedrooms": 2, "median": 280000, "sample": 47},
            {"zip": "98103", "bedrooms": 1, "median": 215000, "sample": 35},
            {"zip": "98103", "bedrooms": 2, "median": 305000, "sample": 29},
        ]
        for c in comparables:
            db.execute(
                text(
                    """
                    INSERT INTO price_comparables (zip, listing_type, bedrooms, median_price, sample_size)
                    VALUES (:zip, 'rent', :beds, :median, :sample)
                    ON CONFLICT (zip, listing_type, bedrooms) DO UPDATE
                    SET median_price = EXCLUDED.median_price, sample_size = EXCLUDED.sample_size
                    """
                ),
                {"zip": c["zip"], "beds": c["bedrooms"], "median": c["median"], "sample": c["sample"]},
            )

        random.seed(42)
        now = datetime.now(timezone.utc)

        for city in CITIES:
            for i in range(7):
                bedrooms = random.choice([1, 1, 2, 2, 3])
                base_median = next(
                    (c["median"] for c in comparables if c["zip"] == city["zip"] and c["bedrooms"] == bedrooms),
                    220000,
                )
                price = int(base_median * random.uniform(0.75, 1.25))
                lat_jitter = random.uniform(-0.02, 0.02)
                lng_jitter = random.uniform(-0.02, 0.02)
                lat = city["lat"] + lat_jitter
                lng = city["lng"] + lng_jitter

                listing = Listing(
                    external_id=f"seed-{city['city']}-{i}",
                    source="seed",
                    listing_type="rent",
                    title=f"{bedrooms}BR in {city['city']}",
                    description="Seeded listing for local development.",
                    address_raw=f"{100 + i} Main St, {city['city']}, {city['state']} {city['zip']}",
                    street=f"{100 + i} Main St",
                    city=city["city"],
                    state=city["state"],
                    zip=city["zip"],
                    lat=lat,
                    lng=lng,
                    location=f"SRID=4326;POINT({lng} {lat})",
                    price=price,
                    bedrooms=bedrooms,
                    bathrooms=1.0 if bedrooms == 1 else 2.0,
                    sqft=600 + bedrooms * 250,
                    amenities={
                        "pets": random.random() > 0.5,
                        "parking": random.random() > 0.4,
                        "laundry": random.random() > 0.5,
                    },
                    photos=[],
                    contact_method="https://example.com/contact",
                    is_active=True,
                    is_moderated=False,
                    listed_at=now - timedelta(days=random.randint(0, 14)),
                    expires_at=now + timedelta(hours=72),
                )
                db.add(listing)

        db.flush()

        # Compute simple price scores for seeded data
        db.execute(
            text(
                """
                UPDATE listings l
                SET price_score = LEAST(100, GREATEST(-100,
                    ROUND(((l.price - pc.median_price)::numeric / pc.median_price) * 100, 2)
                )),
                price_score_at = NOW()
                FROM price_comparables pc
                WHERE l.zip = pc.zip
                  AND l.listing_type = pc.listing_type
                  AND l.bedrooms = pc.bedrooms
                  AND l.source = 'seed'
                """
            )
        )
        db.commit()
        print("Seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
