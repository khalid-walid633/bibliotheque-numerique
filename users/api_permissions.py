
from rest_framework.permissions import BasePermission

from .models import Utilisateur


class IsAdmin(BasePermission):
    message = "Accès réservé aux administrateurs."

    def has_permission(self, request, view):
        user = request.user

        return (
            user.is_authenticated
            and (
                user.is_superuser
                or user.role == Utilisateur.Role.ADMIN
            )
        )


class IsAdminOrBibliothecaire(BasePermission):
    message = "Accès réservé au personnel de la bibliothèque."

    def has_permission(self, request, view):
        user = request.user

        return (
            user.is_authenticated
            and (
                user.is_superuser
                or user.role in [
                    Utilisateur.Role.ADMIN,
                    Utilisateur.Role.BIBLIOTHECAIRE,
                ]
            )
        )
