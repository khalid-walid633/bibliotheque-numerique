from django.db import models
from django.contrib.auth.models import AbstractUser


class Utilisateur(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrateur'
        BIBLIOTHECAIRE = 'BIBLIOTHECAIRE', 'Bibliothécaire'
        ABONNE = 'ABONNE', 'Abonné'

    email = models.EmailField(unique=True)

    telephone = models.CharField(
        max_length=20,
        blank=True
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.ABONNE
    )

    # --- Aides pour les rôles (une seule règle, utilisée partout) ---

    @property
    def est_admin(self):
        """Administrateur (ou superutilisateur Django)."""
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def est_personnel(self):
        """Administrateur ou bibliothécaire."""
        return self.is_superuser or self.role in (
            self.Role.ADMIN,
            self.Role.BIBLIOTHECAIRE,
        )

    @property
    def est_abonne(self):
        """Abonné simple (ni personnel, ni superutilisateur)."""
        return not self.is_superuser and self.role == self.Role.ABONNE

    def __str__(self):
        return self.username