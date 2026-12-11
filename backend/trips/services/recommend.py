"""Route summary and ranking."""
from .risk import Risk


def summarize(checkpoints: list[tuple[float, Risk]]) -> dict:
    """checkpoints: (mile, risk), sorted by mile, including start and end.

    Each checkpoint covers half of the gap on both sides of it. O(n).
    """
    miles = {risk: 0.0 for risk in Risk}
    for (start, risk_a), (end, risk_b) in zip(checkpoints, checkpoints[1:]):
        half = (end - start) / 2
        miles[risk_a] += half
        miles[risk_b] += half

    total = sum(miles.values())
    weighted = sum(risk * length for risk, length in miles.items())
    return {
        "no_travel_miles": round(miles[Risk.NO_TRAVEL], 1),
        "severe_miles": round(miles[Risk.SEVERE], 1),
        "high_miles": round(miles[Risk.HIGH], 1),
        "avg_risk": round(weighted / total, 2) if total else 0.0,
        "max_risk": max((risk for _, risk in checkpoints), default=Risk.LOW),
    }


def rank_key(route: dict) -> tuple:
    """Smaller is better. Python compares tuples left to right."""
    return (
        route["no_travel_miles"],
        route["severe_miles"],
        route["high_miles"],
        route["avg_risk"],
        route["duration_min"],
    )


def recommend(routes: list[dict]) -> dict:
    return min(routes, key=rank_key)