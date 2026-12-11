from datetime import datetime, timedelta, timezone
from unittest import mock

from django.test import SimpleTestCase

from trips.services.routing import RoutingError


def body(**changes):
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    return {"origin": "a", "destination": "b", "load_lb": 36500,
            "departure": tomorrow.strftime("%Y-%m-%dT%H:%M"), **changes}


class PlanApiTests(SimpleTestCase):
    def post(self, data):
        return self.client.post("/api/plan/", data, content_type="application/json")

    def test_rejects_bad_input(self):
        response = self.post(body(load_lb=-1, interval_mi=7))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"load_lb", "interval_mi"})

    def test_reports_provider_errors(self):
        with mock.patch("trips.views.build_plan", side_effect=RoutingError("Place not found")):
            response = self.post(body())
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json(), {"error": "Place not found"})