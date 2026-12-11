"""Checkpoints every N miles along a route."""
from bisect import bisect_left
from math import ceil


def sample(route: dict, interval_mi: int) -> list[tuple[float, tuple[float, float]]]:
    """(mile, (lat, lon)) from start to end. O(k log n) using binary search."""
    miles, points = route["miles"], route["points"]
    total = miles[-1]
    targets = [i * interval_mi for i in range(ceil(total / interval_mi))] + [total]

    result = []
    for mile in targets:
        i = bisect_left(miles, mile)
        if i == 0:
            result.append((mile, points[0]))
            continue
        # Interpolate between the two route points around this mile
        gap = miles[i] - miles[i - 1]
        t = (mile - miles[i - 1]) / gap if gap else 0
        (lat1, lon1), (lat2, lon2) = points[i - 1], points[i]
        result.append((mile, (lat1 + (lat2 - lat1) * t, lon1 + (lon2 - lon1) * t)))
    return result