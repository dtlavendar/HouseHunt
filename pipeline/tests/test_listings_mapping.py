from pipeline.ingest.listings_api import _amenities, _to_cents, map_listing


def test_to_cents_converts_dollars() -> None:
    assert _to_cents(1234.56) == 123456
    assert _to_cents(None) is None
    assert _to_cents("oops") is None


def test_amenities_detects_tags() -> None:
    a = _amenities(["pets_allowed", "in-unit laundry", "garage"])
    assert a == {"pets": True, "parking": True, "laundry": True}

    a = _amenities([])
    assert a == {"pets": False, "parking": False, "laundry": False}


def test_map_listing_happy_path() -> None:
    raw = {
        "listing_id": "abc123",
        "list_price": 1850.0,
        "href": "https://example.com/listing/abc123",
        "description": {"name": "Cozy 1BR", "text": "Hello", "beds": 1, "baths": 1.0, "sqft": 650},
        "location": {
            "address": {
                "line": "123 Main St",
                "city": "Austin",
                "state_code": "TX",
                "postal_code": "78704",
                "coordinate": {"lat": 30.245, "lon": -97.770},
            }
        },
        "photos": [{"href": "https://example.com/p1.jpg"}],
        "tags": ["pets_allowed"],
    }
    mapped = map_listing(raw, "rent")
    assert mapped is not None
    assert mapped["external_id"] == "abc123"
    assert mapped["price"] == 185000
    assert mapped["zip"] == "78704"
    assert mapped["amenities"]["pets"] is True


def test_map_listing_skips_when_required_fields_missing() -> None:
    assert map_listing({}, "rent") is None
    assert map_listing({"listing_id": "x"}, "rent") is None
