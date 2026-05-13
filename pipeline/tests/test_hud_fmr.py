from pipeline.ingest.hud_fmr import FmrRow, parse_rows


def test_zip_padded_to_five_digits() -> None:
    row = FmrRow(zip="1234", bedrooms=1, median_price_cents=180000)
    assert row.zip == "01234"


def test_parse_rows_yields_per_zip_per_bedroom() -> None:
    payload = {
        "counties": [
            {
                "zip_code": ["78704", "78705"],
                "efficiency": "1500.00",
                "one_bedroom": "1750.00",
                "two_bedroom": "2200.00",
                "three_bedroom": None,
                "four_bedroom": "",
            }
        ],
        "metroareas": [],
    }
    rows = list(parse_rows(payload))
    # 2 zips × 3 valid bedroom values = 6 rows
    assert len(rows) == 6
    assert any(r.zip == "78704" and r.bedrooms == 0 and r.median_price_cents == 150000 for r in rows)
    assert any(r.zip == "78705" and r.bedrooms == 2 and r.median_price_cents == 220000 for r in rows)


def test_parse_rows_skips_invalid_prices() -> None:
    payload = {
        "counties": [
            {
                "zip_code": ["78704"],
                "one_bedroom": "not a number",
                "two_bedroom": "2200.00",
            }
        ],
        "metroareas": [],
    }
    rows = list(parse_rows(payload))
    assert len(rows) == 1
    assert rows[0].bedrooms == 2


def test_parse_rows_handles_empty_payload() -> None:
    assert list(parse_rows({"counties": [], "metroareas": []})) == []
