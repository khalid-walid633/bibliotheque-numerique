
from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):

    type_notification_display = serializers.CharField(
        source="get_type_notification_display",
        read_only=True,
    )

    emprunt_id = serializers.IntegerField(
        source="emprunt.id",
        read_only=True,
    )

    class Meta:
        model = Notification
        fields = [
            "id",
            "emprunt_id",
            "type_notification",
            "type_notification_display",
            "titre",
            "message",
            "est_lue",
            "date_creation",
            "date_lecture",
        ]

        read_only_fields = fields
