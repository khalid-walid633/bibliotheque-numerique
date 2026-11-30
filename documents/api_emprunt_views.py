from .notifications import notifier_refus
from django.db import transaction
from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from .models import Emprunt
from .api_permissions import (
    IsAbonne,
    IsAdminOrBibliothecaire,
    IsOwnerOrStaff,
    IsRoleBibliotheque,
)
from .api_emprunt_serializers import (
    EmpruntSerializer,
    EmpruntCreateSerializer,
)
from .services import (
    valider_emprunt,
    enregistrer_retour,
)


class EmpruntListAPIView(generics.ListAPIView):
    """
    Liste des emprunts accessibles à l'utilisateur connecté.
    Le personnel voit tous les emprunts.
    Un abonné voit uniquement les siens.
    """

    serializer_class = EmpruntSerializer
    permission_classes = [IsRoleBibliotheque]

    def get_queryset(self):

        queryset = Emprunt.objects.select_related(
            "abonne",
            "bibliothecaire",
            "exemplaire__document",
        ).prefetch_related(
            "penalite"
        ).order_by("-date_demande")

        role = self.request.user.role

        if role in ["ADMIN", "BIBLIOTHECAIRE"]:
            return queryset

        if role == "ABONNE":
            return queryset.filter(
                abonne=self.request.user
            )

        return queryset.none()


class EmpruntCreateAPIView(generics.CreateAPIView):
    """
    Un abonné peut demander un exemplaire disponible.
    """

    serializer_class = EmpruntCreateSerializer
    permission_classes = [IsAbonne]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        emprunt = serializer.save()

        resultat = EmpruntSerializer(
            emprunt,
            context=self.get_serializer_context()
        )

        return Response(
            resultat.data,
            status=status.HTTP_201_CREATED
        )


class EmpruntDetailAPIView(generics.RetrieveAPIView):
    """
    Un abonné consulte uniquement son emprunt.
    Le personnel peut consulter tous les emprunts.
    """

    serializer_class = EmpruntSerializer
    permission_classes = [
        IsAuthenticated,
        IsOwnerOrStaff,
    ]

    def get_queryset(self):

        queryset = Emprunt.objects.select_related(
            "abonne",
            "bibliothecaire",
            "exemplaire__document",
        ).prefetch_related(
            "penalite"
        )

        if self.request.user.role in [
            "ADMIN",
            "BIBLIOTHECAIRE",
        ]:
            return queryset

        return queryset.filter(
            abonne=self.request.user
        )


class EmpruntActionAPIView(APIView):
    """
    Classe de base pour les actions réservées au personnel.
    """

    permission_classes = [IsAdminOrBibliothecaire]

    def get_emprunt(self, pk):

        return get_object_or_404(
            Emprunt.objects.select_related(
                "abonne",
                "bibliothecaire",
                "exemplaire__document",
            ),
            pk=pk,
        )

    def reponse_emprunt(self, emprunt):

        serializer = EmpruntSerializer(emprunt)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class AccepterEmpruntAPIView(EmpruntActionAPIView):
    """
    Accepter une demande d'emprunt.
    """

    @extend_schema(
        summary="Accepter une demande d'emprunt",
        description=(
            "Accepte une demande en attente, "
            "réserve l'exemplaire et définit la date limite."
        ),
        request=None,
        responses={200: EmpruntSerializer},
    )
    def post(self, request, pk):

        emprunt = self.get_emprunt(pk)

        try:
            emprunt = valider_emprunt(
                emprunt_id=emprunt.pk,
                bibliothecaire=request.user,
            )

        except DjangoValidationError as erreur:
            return Response(
                {"detail": str(erreur)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return self.reponse_emprunt(emprunt)


class RefuserEmpruntAPIView(EmpruntActionAPIView):
    """
    Refuser une demande en attente.
    """

    @extend_schema(
        summary="Refuser une demande d'emprunt",
        description=(
            "Refuse une demande qui est encore en attente "
            "de validation."
        ),
        request=None,
        responses={200: EmpruntSerializer},
    )
    def post(self, request, pk):

        with transaction.atomic():

            emprunt = get_object_or_404(
                Emprunt.objects.select_for_update(),
                pk=pk,
            )

            if emprunt.statut != Emprunt.Statut.DEMANDEE:
                return Response(
                    {
                        "detail": (
                            "Cette demande n'est pas en attente."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            emprunt.statut = Emprunt.Statut.REFUSEE
            emprunt.bibliothecaire = request.user

            emprunt.save(
                update_fields=[
                    "statut",
                    "bibliothecaire",
                ]
            )
            notifier_refus(emprunt)

        emprunt = self.get_emprunt(pk)

        return self.reponse_emprunt(emprunt)


class RetourEmpruntAPIView(EmpruntActionAPIView):
    """
    Enregistrer le retour d'un emprunt actif.
    """

    @extend_schema(
        summary="Enregistrer le retour d'un emprunt",
        description=(
            "Clôture un emprunt, libère l'exemplaire "
            "et calcule une éventuelle pénalité de retard."
        ),
        request=None,
        responses={200: EmpruntSerializer},
    )
    def post(self, request, pk):

        emprunt = self.get_emprunt(pk)

        try:
            emprunt = enregistrer_retour(
                emprunt_id=emprunt.pk,
                bibliothecaire=request.user,
            )

        except DjangoValidationError as erreur:
            return Response(
                {"detail": str(erreur)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return self.reponse_emprunt(emprunt)
