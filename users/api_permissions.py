from rest_framework.permissions import BasePermission

from .models import Utilisateur


class IsAdmin(BasePermission):
    """Autorise uniquement les administrateurs."""

    message = "Accès réservé aux administrateurs."

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and user.est_admin


class IsAdminOrBibliothecaire(BasePermission):
    """Autorise les administrateurs et les bibliothécaires."""

    message = "Accès réservé au personnel de la bibliothèque."

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and user.est_personnel


class IsAbonne(BasePermission):
    """Autorise uniquement les abonnés."""

    message = "Accès réservé aux abonnés."

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and user.est_abonne


class IsRoleBibliotheque(BasePermission):
    """Autorise tout utilisateur connecté ayant un rôle valide."""

    message = "Votre rôle ne permet pas d'accéder à cette ressource."

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and (
            user.is_superuser
            or user.role in Utilisateur.Role.values
        )


class IsOwnerOrStaff(IsRoleBibliotheque):
    """
    - Un abonné ne voit que ses propres emprunts.
    - L'administrateur et le bibliothécaire voient tous les emprunts.
    """

    message = "Vous ne pouvez pas consulter cet emprunt."

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.est_personnel:
            return True

        return obj.abonne_id == user.id
