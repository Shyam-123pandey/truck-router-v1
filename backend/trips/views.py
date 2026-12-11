from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .serializers import PlanRequestSerializer
from .services.geo import haversine_mi
from .services.heatmap import build_heatmap
from .services.plan import build_plan
from .services.routing import RoutingError
from .services.weather import WeatherError


def thin(points, spacing_mi=1.0):
    """Fewer map points means a smaller response and a smoother map."""
    if len(points) <= 2:
        return points
    kept = [points[0]]
    for point in points[1:-1]:
        if haversine_mi(kept[-1], point) >= spacing_mi:
            kept.append(point)
    return kept + [points[-1]]


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    def get(self, request):
        return Response({"status": "ok", "service": "atlasroute-api"})


class PlanView(APIView):
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        serializer = PlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            plan = build_plan(**data)
            plan["heatmap"] = build_heatmap(plan["routes"], plan["departure"], data["load_lb"])
        except (RoutingError, WeatherError) as error:
            return Response({"error": str(error)}, status=422)

        for route in plan["routes"]:
            route["points"] = thin(route["points"])
        return Response(plan)
