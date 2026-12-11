"""Hourly risk along all route corridors for the 0-48h slider."""
from datetime import datetime

from .geo import cumulative_miles
from .risk import load_risk, rain_risk, snow_risk, wind_risk
from .sampling import sample
from .weather import cell_of, conditions_at, fetch_forecasts

SPACING_MI = 25
HOURS = range(49)


def build_heatmap(routes: list[dict], departure: str, load_lb: float) -> list[dict]:
    cells = set()
    for route in routes:
        line = {"points": route["points"], "miles": cumulative_miles(route["points"])}
        cells.update(cell_of(point) for _, point in sample(line, SPACING_MI))

    start = datetime.fromisoformat(departure).timestamp()
    forecasts = fetch_forecasts(cells)  # mostly cached by the plan step

    result = []
    for cell in sorted(cells):
        wind_levels, precip_levels = [], []
        for hour in HOURS:
            wind, rain, snow = conditions_at(forecasts[cell], start + hour * 3600)
            wind_levels.append(max(wind_risk(wind), load_risk(wind, load_lb)))
            precip_levels.append(max(rain_risk(rain), snow_risk(snow)))
        result.append({"lat": cell[0], "lon": cell[1],
                       "wind": wind_levels, "precip": precip_levels})
    return result