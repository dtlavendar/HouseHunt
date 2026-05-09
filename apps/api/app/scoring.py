def price_score_label(score: float | None) -> str:
    if score is None:
        return "No data"
    if score < -5:
        return f"{abs(round(score))}% below market"
    if score > 5:
        return f"{round(score)}% above market"
    return "At market rate"
