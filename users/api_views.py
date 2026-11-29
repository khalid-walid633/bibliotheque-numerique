
from django.shortcuts import get_object_or_404

from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from .models import Utilisateur

from .api_serializers import (
    InscriptionSerializer,
    ProfilSerializer,
    UtilisateurSerializer,
)

from .api_permissions import (
    IsAdmin,
    IsAdminOrBibliothecaire,
)


class InscriptionAPIView(generics.CreateAPIView):
    """
    Inscription publique d'un nouvel abonné.
    Le rôle est automatiquement défini à ABONNE.
    """

    queryset = Utilisateur.objects.all()
    serializer_class = InscriptionSerializer
    permission_classes = [AllowAny]


class ProfilAPIView(generics.RetrieveUpdateAPIView):
    """
    Consultation et modification du profil personnel.
    """

    serializer_class = ProfilSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class UtilisateurListAPIView(generics.ListAPIView):
    """
    Liste des utilisateurs.
    Accessible à l'administrateur et au bibliothécaire.
    """

    serializer_class = UtilisateurSerializer
    permission_classes = [IsAdminOrBibliothecaire]

    def get_queryset(self):
        return Utilisateur.objects.all().order_by("username")


class UtilisateurDetailAPIView(generics.RetrieveUpdateAPIView):
    """
    Consultation d'un utilisateur par son identifiant.
    Modification réservée à l'administrateur.
    """

    queryset = Utilisateur.objects.all()
    serializer_class = UtilisateurSerializer

    def get_permissions(self):
        if self.request.method in ["PUT", "PATCH"]:
            return [IsAdmin()]

        return [IsAdminOrBibliothecaire()]

    def get_object(self):
        return get_object_or_404(
            Utilisateur.objects.all(),
            pk=self.kwargs["pk"],
        )
