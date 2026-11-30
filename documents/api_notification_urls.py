
from django.urls import path

from .api_notification_views import (
    NotificationListAPIView,
    NotificationDetailAPIView,
    NotificationNonLuesAPIView,
    NotificationMarquerLueAPIView,
    NotificationToutMarquerLueAPIView,
)


urlpatterns = [
    path(
        "",
        NotificationListAPIView.as_view(),
        name="api_notifications",
    ),

    path(
        "non-lues/",
        NotificationNonLuesAPIView.as_view(),
        name="api_notifications_non_lues",
    ),

    path(
        "tout-marquer-lu/",
        NotificationToutMarquerLueAPIView.as_view(),
        name="api_notifications_tout_marquer_lu",
    ),

    path(
        "<int:pk>/",
        NotificationDetailAPIView.as_view(),
        name="api_notification_detail",
    ),

    path(
        "<int:pk>/marquer-lu/",
        NotificationMarquerLueAPIView.as_view(),
        name="api_notification_marquer_lu",
    ),
]
