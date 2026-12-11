"""Pure risk rules from the assessment. No Django, no network."""
from bisect import bisect_right
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


# Lower bound of Moderate, High, Severe, (No Travel)
WIND_MPH = (25, 35, 45, 55)
RAIN_IN_HR = (0.10, 0.25, 0.50)
SNOW_IN_HR = (0.5, 1.0, 2.0)


def wind_risk(mph: float) -> Risk:
    return Risk(bisect_right(WIND_MPH, mph))


def rain_risk(rate: float) -> Risk:
    # No Travel is strictly above 1.00; exactly 1.00 is still Severe
    return Risk.NO_TRAVEL if rate > 1.0 else Risk(bisect_right(RAIN_IN_HR, rate))


def snow_risk(rate: float) -> Risk:
    # No Travel is strictly above 3.0
    return Risk.NO_TRAVEL if rate > 3.0 else Risk(bisect_right(SNOW_IN_HR, rate))


def load_risk(wind_mph: float, load_lb: float) -> Risk:
    if wind_mph >= 45 and load_lb > 30_000:
        return Risk.NO_TRAVEL
    if wind_mph >= 35 and load_lb > 40_000:
        return Risk.SEVERE
    return Risk.LOW


def classify(wind_mph: float, rain: float, snow: float, load_lb: float) -> Risk:
    """The worst of all hazards wins."""
    return max(
        wind_risk(wind_mph),
        rain_risk(rain),
        snow_risk(snow),
        load_risk(wind_mph, load_lb),
    )