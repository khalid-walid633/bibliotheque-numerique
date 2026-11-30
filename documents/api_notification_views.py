
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from .models import Notification
from .api_notification_serializers import NotificationSerializer


class NotificationListAPIView(generics.ListAPIView):
    """
    Liste les notifications de l'utilisateur connecté.
    """

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        queryset = Notification.objects.filter(
            destinataire=self.request.user
        ).select_related(
            "emprunt",
            "emprunt__exemplaire__document",
        )

        statut = self.request.query_params.get("statut")

        if statut == "lues":
            queryset = queryset.filter(est_lue=True)

        elif statut == "non_lues":
            queryset = queryset.filter(est_lue=False)

        return queryset


class NotificationDetailAPIView(generics.RetrieveAPIView):
    """
    Consulte une notification appartenant à l'utilisateur connecté.
    """

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        return Notification.objects.filter(
            destinataire=self.request.user
        )


class NotificationNonLuesAPIView(APIView):
    """
    Retourne le nombre de notifications non lues.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Compter les notifications non lues",
        responses={200: dict},
    )
    def get(self, request):

        nombre = Notification.objects.filter(
            destinataire=request.user,
            est_lue=False,
        ).count()

        return Response({
            "nombre_non_lues": nombre,
        })


class NotificationMarquerLueAPIView(APIView):
    """
    Marque une notification comme lue.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Marquer une notification comme lue",
        request=None,
        responses={200: dict},
    )
    def post(self, request, pk):

        notification = get_object_or_404(
            Notification,
            pk=pk,
            destinataire=request.user,
        )

        if not notification.est_lue:

            notification.est_lue = True
            notification.date_lecture = timezone.now()

            notification.save(
                update_fields=[
                    "est_lue",
                    "date_lecture",
                ]
            )

        return Response({
            "detail": "Notification marquée comme lue.",
            "notification_id": notification.pk,
            "est_lue": notification.est_lue,
        }, status=status.HTTP_200_OK)


class NotificationToutMarquerLueAPIView(APIView):
    """
    Marque toutes les notifications de l'utilisateur comme lues.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Marquer toutes les notifications comme lues",
        request=None,
        responses={200: dict},
    )
    def post(self, request):

        maintenant = timezone.now()

        nombre = Notification.objects.filter(
            destinataire=request.user,
            est_lue=False,
        ).update(
            est_lue=True,
            date_lecture=maintenant,
        )

        return Response({
            "detail": "Toutes les notifications ont été marquées comme lues.",
            "notifications_modifiees": nombre,
        }, status=status.HTTP_200_OK)
