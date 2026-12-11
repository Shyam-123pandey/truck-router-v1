"""Joins routing, sampling, weather, risk and recommendation."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .recommend import recommend, summarize
from .risk import classify
from .routing import geocode, get_routes
from .sampling import sample
from .weather import cell_of, conditions_at, fetch_forecasts


def _checkpoints(route, samples, forecasts, start_utc, load_lb) -> list[dict]:
    total = samples[-1][0]
    result = []
    for mile, point in samples:
        # Assumes a steady average speed, with no rest stops
        eta = start_utc + timedelta(minutes=route["duration_min"] * mile / total)
        forecast = forecasts[cell_of(point)]
        wind, rain, snow = conditions_at(forecast, eta.timestamp())
        result.append({
            "mile": round(mile, 1),
            "lat": round(point[0], 5),
            "lon": round(point[1], 5),
            "eta": eta.astimezone(ZoneInfo(forecast["tz"])).isoformat(timespec="minutes"),
            "wind_mph": round(wind, 1),
            "rain_in_hr": round(rain, 2),
            "snow_in_hr": round(snow, 2),
            "risk": classify(wind, rain, snow, load_lb),
        })
    return result


def build_plan(origin: str, destination: str, departure: str, load_lb: float, interval_mi: int) -> dict:
    """departure is local time at the origin, like 2026-12-12T06:00."""
    start_point, end_point = geocode(origin), geocode(destination)
    origin_cell = cell_of(start_point)
    origin_tz = fetch_forecasts({origin_cell})[origin_cell]["tz"]
    start = datetime.fromisoformat(departure).replace(tzinfo=ZoneInfo(origin_tz))
    start_utc = start.astimezone(timezone.utc)

    is_future = start_utc > datetime.now(timezone.utc)
    depart_at = start.isoformat(timespec="seconds") if is_future else None
    routes = get_routes(start_point, end_point, load_lb, depart_at)

    # Collect every grid cell first, so shared roads are downloaded only once
    all_samples = [sample(route, interval_mi) for route in routes]
    forecasts = fetch_forecasts({cell_of(p) for samples in all_samples for _, p in samples})

    results = []
    for number, (route, samples) in enumerate(zip(routes, all_samples), start=1):
        checkpoints = _checkpoints(route, samples, forecasts, start_utc, load_lb)
        results.append({
            "id": number,
            "distance_mi": route["distance_mi"],
            "duration_min": route["duration_min"],
            "points": route["points"],
            "checkpoints": checkpoints,
            **summarize([(c["mile"], c["risk"]) for c in checkpoints]),
        })

    best = recommend(results)
    return {
        "departure": start.isoformat(timespec="minutes"),
        "recommended_id": best["id"],
        "safe_to_travel": best["no_travel_miles"] == 0,
        "routes": results,
    }