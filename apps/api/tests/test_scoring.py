from app.scoring import price_score_label


def test_no_data() -> None:
    assert price_score_label(None) == "No data"


def test_below_market() -> None:
    assert price_score_label(-15.0) == "15% below market"


def test_at_market() -> None:
    assert price_score_label(-2.0) == "At market rate"
    assert price_score_label(0) == "At market rate"
    assert price_score_label(4.0) == "At market rate"


def test_above_market() -> None:
    assert price_score_label(12.5) == "12% above market"
