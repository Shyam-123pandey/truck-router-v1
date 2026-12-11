"""TomTom geocoding and truck routing."""
from bisect import bisect_left
from hashlib import sha1
from math import cos, radians
from urllib.parse import quote

import requests
from django.conf import settings
from django.core.cache import cache

from .geo import Point, cumulative_miles, haversine_mi

BASE_URL = "https://api.tomtom.com"
TRUCK_EMPTY_LB = 35_000  # assumption: tractor + empty trailer
MAX_GROSS_LB = 80_000
ROUTES_WANTED = 3


class RoutingError(Exception):
    pass


def _get(path: str, **params) -> dict:
    if not settings.TOMTOM_API_KEY:
        raise RoutingError("TomTom API key is not configured on the backend")
    try:
        response = requests.get(
            f"{BASE_URL}{path}",
            params={**params, "key": settings.TOMTOM_API_KEY},
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise RoutingError("TomTom returned an unexpected response")
        return data
    except requests.RequestException as error:
        # The original message contains the URL with the API key, so drop it.
        status = getattr(error.response, "status_code", "no response")
        raise RoutingError(f"TomTom request failed ({status})") from None
    except ValueError:
        raise RoutingError("TomTom returned invalid JSON") from None


def _cache_key(*parts) -> str:
    return sha1("|".join(map(str, parts)).encode()).hexdigest()


def geocode(place: str) -> Point:
    def fetch():
        data = _get(f"/search/2/geocode/{quote(place, safe='')}.json",
                    limit=1, countrySet="US,CA")
        if not data.get("results"):
            raise RoutingError(f"Place not found: {place}")
        position = data["results"][0]["position"]
        return position["lat"], position["lon"]

    return cache.get_or_set(_cache_key("geo", place.strip().lower()), fetch, 86_400)


def _request_routes(locations: str, load_lb: float, depart_at: str | None, alternatives: int) -> list[dict]:
    gross_lb = min(load_lb + TRUCK_EMPTY_LB, MAX_GROSS_LB)
    params = {
        "travelMode": "truck",
        "vehicleCommercial": "true",
        "vehicleWeight": round(gross_lb * 0.45359237),  # TomTom uses kg
        "maxAlternatives": alternatives,
    }
    if depart_at:
        params["departAt"] = depart_at
    data = _get(f"/routing/1/calculateRoute/{locations}/json", **params)
    return [_parse(route) for route in data.get("routes", [])]


def _parse(route: dict) -> dict:
    points = [(p["latitude"], p["longitude"]) for leg in route["legs"] for p in leg["points"]]
    miles = cumulative_miles(points)
    distance = route["summary"]["lengthInMeters"] / 1609.344
    scale = distance / miles[-1] if miles[-1] else 1
    return {
        "points": points,
        "miles": [m * scale for m in miles],
        "distance_mi": round(distance, 1),
        "duration_min": round(route["summary"]["travelTimeInSeconds"] / 60),
    }


def _point_at(route: dict, fraction: float) -> Point:
    index = bisect_left(route["miles"], route["miles"][-1] * fraction)
    return route["points"][min(index, len(route["points"]) - 1)]


def _is_new(route: dict, chosen: list[dict]) -> bool:
    """Different if it is over 10 miles away at 25%, 50% or 75% of the trip."""
    return all(
        any(haversine_mi(_point_at(route, f), _point_at(other, f)) > 10 for f in (0.25, 0.5, 0.75))
        for other in chosen
    )


def _detour_points(origin: Point, destination: Point):
    """Points to the left and right of the straight line's midpoint."""
    mid_lat = (origin[0] + destination[0]) / 2
    mid_lon = (origin[1] + destination[1]) / 2
    shrink = cos(radians(mid_lat))
    dx = (destination[1] - origin[1]) * shrink
    dy = destination[0] - origin[0]
    for factor in (0.15, -0.15, 0.3, -0.3):
        yield mid_lat + factor * dx, mid_lon - factor * dy / shrink


def get_routes(origin: Point, destination: Point, load_lb: float, depart_at: str | None = None) -> list[dict]:
    """Up to 3 distinct truck routes."""
    key = _cache_key("routes", origin, destination, load_lb, depart_at)
    cached = cache.get(key)
    if cached:
        return cached

    start = f"{origin[0]},{origin[1]}"
    end = f"{destination[0]},{destination[1]}"
    routes: list[dict] = []
    for route in _request_routes(f"{start}:{end}", load_lb, depart_at, ROUTES_WANTED - 1):
        if _is_new(route, routes):
            routes.append(route)

    for lat, lon in _detour_points(origin, destination):
        if len(routes) >= ROUTES_WANTED:
            break
        via = f"circle({lat:.5f},{lon:.5f},50000)"
        try:
            found = _request_routes(f"{start}:{via}:{end}", load_lb, depart_at, 0)
        except RoutingError:
            continue
        for route in found:
            too_long = routes and route["distance_mi"] > 1.5 * routes[0]["distance_mi"]
            if not too_long and _is_new(route, routes):
                routes.append(route)

    if not routes:
        raise RoutingError("No truck route found")
    routes = routes[:ROUTES_WANTED]
    cache.set(key, routes, 900)
    return routes
