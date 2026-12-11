"""Small geometry helpers."""
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_MI = 3958.8
Point = tuple[float, float]  # (lat, lon)


def haversine_mi(a: Point, b: Point) -> float:
    lat1, lon1, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MI * asin(sqrt(h))


def cumulative_miles(points: list[Point]) -> list[float]:
    """Distance from the start to every point. Built once, O(n)."""
    miles = [0.0]
    for a, b in zip(points, points[1:]):
        miles.append(miles[-1] + haversine_mi(a, b))
    return miles