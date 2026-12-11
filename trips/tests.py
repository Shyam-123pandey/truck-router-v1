from unittest import TestCase

from trips.services.recommend import recommend, summarize
from trips.services.risk import Risk, classify, rain_risk, snow_risk, wind_risk


class RiskTests(TestCase):
    def test_wind_edges(self):
        cases = {24.9: 0, 25: 1, 35: 2, 45: 3, 55: 4}
        for mph, expected in cases.items():
            self.assertEqual(wind_risk(mph), expected, mph)

    def test_rain_and_snow_edges(self):
        self.assertEqual(rain_risk(0.25), Risk.HIGH)
        self.assertEqual(rain_risk(1.00), Risk.SEVERE)
        self.assertEqual(rain_risk(1.01), Risk.NO_TRAVEL)
        self.assertEqual(snow_risk(3.0), Risk.SEVERE)
        self.assertEqual(snow_risk(3.1), Risk.NO_TRAVEL)

    def test_load_rules(self):
        self.assertEqual(classify(45, 0, 0, 30_000), Risk.SEVERE)
        self.assertEqual(classify(45, 0, 0, 30_001), Risk.NO_TRAVEL)
        self.assertEqual(classify(35, 0, 0, 40_000), Risk.HIGH)
        self.assertEqual(classify(35, 0, 0, 40_001), Risk.SEVERE)


class RecommendTests(TestCase):
    def test_miles_are_split_between_checkpoints(self):
        result = summarize([(0, Risk.LOW), (50, Risk.SEVERE), (100, Risk.LOW)])
        self.assertEqual(result["severe_miles"], 50)
        self.assertEqual(result["avg_risk"], 1.5)

    def test_no_travel_loses_even_if_faster(self):
        base = {"severe_miles": 0, "high_miles": 0, "avg_risk": 0}
        closed = {**base, "no_travel_miles": 10, "duration_min": 100}
        open_ = {**base, "no_travel_miles": 0, "severe_miles": 80, "duration_min": 900}
        self.assertIs(recommend([closed, open_]), open_)