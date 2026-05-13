from pipeline.scoring.compute import compute_score


def test_below_market_returns_negative() -> None:
    assert compute_score(170000, 200000) == -15.0


def test_above_market_returns_positive() -> None:
    assert compute_score(230000, 200000) == 15.0


def test_at_market_is_zero() -> None:
    assert compute_score(200000, 200000) == 0.0


def test_score_is_capped() -> None:
    # 10x the market should clamp at +100
    assert compute_score(2_000_000, 200000) == 100.0
    assert compute_score(0, 200000) == -100.0


def test_zero_median_does_not_blow_up() -> None:
    assert compute_score(150000, 0) == 0.0
