
from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """
    Autorise uniquement les administrateurs.
    """

    message = "Accès réservé aux administrateurs."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "ADMIN"
        )


class IsAdminOrBibliothecaire(BasePermission):
    """
    Autorise les administrateurs et les bibliothécaires.
    """

    message = "Accès réservé au personnel de la bibliothèque."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ["ADMIN", "BIBLIOTHECAIRE"]
        )


class IsAbonne(BasePermission):
    """
    Autorise uniquement les abonnés.
    """

    message = "Accès réservé aux abonnés."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "ABONNE"
        )


class IsRoleBibliotheque(BasePermission):
    """
    Autorise uniquement les utilisateurs ayant un rôle valide.
    """

    message = "Votre rôle ne permet pas d'accéder à cette ressource."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in [
                "ADMIN",
                "BIBLIOTHECAIRE",
                "ABONNE",
            ]
        )


class IsOwnerOrStaff(BasePermission):
    """
    Autorise :
    - Un abonné à consulter uniquement ses propres emprunts.
    - Un administrateur ou bibliothécaire à consulter tous les emprunts.
    """

    message = "Vous ne pouvez pas consulter cet emprunt."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in [
                "ADMIN",
                "BIBLIOTHECAIRE",
                "ABONNE",
            ]
        )

    def has_object_permission(self, request, view, obj):

        if request.user.role in ["ADMIN", "BIBLIOTHECAIRE"]:
            return True

        if request.user.role == "ABONNE":
            return obj.abonne_id == request.user.id

        return False
