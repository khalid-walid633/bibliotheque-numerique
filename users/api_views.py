
from django.shortcuts import get_object_or_404

from rest_framework import generics, filters, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Utilisateur

from .api_serializers import (
    InscriptionSerializer,
    ProfilSerializer,
    UtilisateurSerializer,
    ChangementMotDePasseSerializer,
)

from .api_permissions import (
    IsAdmin,
    IsAdminOrBibliothecaire,
)


class InscriptionAPIView(generics.CreateAPIView):
    """Inscription publique d'un nouvel abonné."""

    queryset = Utilisateur.objects.all()
    serializer_class = InscriptionSerializer
    permission_classes = [AllowAny]


class ProfilAPIView(generics.RetrieveUpdateAPIView):
    """Consultation et modification du profil personnel."""

    serializer_class = ProfilSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user


class ChangementMotDePasseAPIView(generics.GenericAPIView):
    """Modification du mot de passe personnel."""

    serializer_class = ChangementMotDePasseSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {"detail": "Mot de passe modifié avec succès."},
            status=status.HTTP_200_OK,
        )


class UtilisateurListAPIView(generics.ListAPIView):
    """
    Liste, recherche, filtres et pagination.
    Accessible à l'administrateur et au bibliothécaire.
    """

    serializer_class = UtilisateurSerializer
    permission_classes = [IsAdminOrBibliothecaire]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "username",
        "first_name",
        "last_name",
        "email",
        "telephone",
    ]

    ordering_fields = [
        "username",
        "email",
        "date_joined",
        "role",
    ]

    ordering = ["username"]

    def get_queryset(self):
        queryset = Utilisateur.objects.all()

        role = self.request.query_params.get("role")
        if role:
            roles_valides = [
                choice[0] for choice in Utilisateur.Role.choices
            ]

            if role not in roles_valides:
                return queryset.none()

            queryset = queryset.filter(role=role)

        actif = self.request.query_params.get("actif")

        if actif is not None:
            if actif.lower() in ["true", "1", "oui"]:
                queryset = queryset.filter(is_active=True)
            elif actif.lower() in ["false", "0", "non"]:
                queryset = queryset.filter(is_active=False)
            else:
                return queryset.none()

        return queryset


class UtilisateurDetailAPIView(generics.RetrieveUpdateAPIView):
    """
    Consultation par le personnel.
    Modification uniquement par l'administrateur.
    """

    queryset = Utilisateur.objects.all()
    serializer_class = UtilisateurSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAdmin()]

        return [IsAdminOrBibliothecaire()]

    def get_object(self):
        return get_object_or_404(
            Utilisateur.objects.all(),
            pk=self.kwargs["pk"],
        )
