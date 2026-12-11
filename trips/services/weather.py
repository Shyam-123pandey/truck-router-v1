"""Open-Meteo forecasts, batched and cached per grid cell."""
from math import ceil

import requests
from django.core.cache import cache

URL = "https://api.open-meteo.com/v1/forecast"
BATCH_SIZE = 100
CACHE_SECONDS = 1800
Cell = tuple[float, float]


class WeatherError(Exception):
    pass


def cell_of(point: tuple[float, float]) -> Cell:
    """About a 7 mile grid, so nearby checkpoints share one forecast."""
    return round(point[0], 1), round(point[1], 1)


def _download(cells: list[Cell]) -> list[dict]:
    params = {
        "latitude": ",".join(str(lat) for lat, _ in cells),
        "longitude": ",".join(str(lon) for _, lon in cells),
        "hourly": "wind_speed_10m,rain,showers,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timeformat": "unixtime",
        "timezone": "auto",
        "forecast_days": 10,
    }
    try:
        response = requests.get(URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        status = getattr(error.response, "status_code", "no response")
        raise WeatherError(f"Weather request failed ({status})") from None
    return data if isinstance(data, list) else [data]


def _compact(location: dict) -> dict:
    hourly = location["hourly"]
    rain = [
        None if r is None or s is None else r + s
        for r, s in zip(hourly["rain"], hourly["showers"])
    ]
    return {
        "tz": location["timezone"],
        "start": hourly["time"][0],
        "wind": hourly["wind_speed_10m"],
        "rain": rain,
        "snow": hourly["snowfall"],
    }


def fetch_forecasts(cells: set[Cell]) -> dict[Cell, dict]:
    keys = {cell: f"wx:{cell[0]}:{cell[1]}" for cell in cells}
    cached = cache.get_many(keys.values())
    result = {cell: cached[key] for cell, key in keys.items() if key in cached}

    missing = sorted(cells - result.keys())
    for i in range(0, len(missing), BATCH_SIZE):
        batch = missing[i : i + BATCH_SIZE]
        fresh = {cell: _compact(data) for cell, data in zip(batch, _download(batch))}
        cache.set_many({keys[c]: f for c, f in fresh.items()}, CACHE_SECONDS)
        result.update(fresh)
    return result


def conditions_at(forecast: dict, timestamp: float) -> tuple[float, float, float]:
    """(wind mph, rain in/hr, snow in/hr) at a time. O(1) lookup."""
    hours = (timestamp - forecast["start"]) / 3600
    now = round(hours)  # wind is the value at that hour
    past = ceil(hours)  # rain and snow are totals of the preceding hour
    if hours < 0 or past >= len(forecast["wind"]):
        raise WeatherError("Trip time is outside the forecast range")
    values = forecast["wind"][now], forecast["rain"][past], forecast["snow"][past]
    if None in values:
        # Never treat missing weather as safe
        raise WeatherError("Forecast is missing data for this trip")
    return values