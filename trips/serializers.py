from datetime import datetime, timedelta, timezone

from rest_framework import serializers


class PlanRequestSerializer(serializers.Serializer):
    origin = serializers.CharField(max_length=100)
    destination = serializers.CharField(max_length=100)
    # Local time at the origin, without a time zone
    departure = serializers.RegexField(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")
    load_lb = serializers.IntegerField(min_value=0, max_value=80_000)
    interval_mi = serializers.ChoiceField(choices=[10, 25, 50], default=25)

    def validate_departure(self, value):
        try:
            when = datetime.fromisoformat(value)
        except ValueError:
            raise serializers.ValidationError("Not a real date or time.")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if not now - timedelta(hours=14) <= when <= now + timedelta(days=5):
            raise serializers.ValidationError("Choose a time from now to 5 days ahead.")
        return value