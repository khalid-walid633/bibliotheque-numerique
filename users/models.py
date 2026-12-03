from django.db import models
from django.contrib.auth.models import AbstractUser


# Groupe Django qui donne aux bibliothecaires le droit de gerer le catalogue
NOM_GROUPE_BIBLIOTHECAIRES = "Bibliothecaires"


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

    def save(self, *args, **kwargs):
        # Un bibliothecaire peut entrer dans /admin/ pour gerer le catalogue.
        # Un abonne ne le peut jamais (sauf superutilisateur).
        if self.role == self.Role.BIBLIOTHECAIRE:
            self.is_staff = True
        elif self.role == self.Role.ABONNE and not self.is_superuser:
            self.is_staff = False

        super().save(*args, **kwargs)

        self._synchroniser_groupe_bibliothecaires()

    def _synchroniser_groupe_bibliothecaires(self):
        from django.contrib.auth.models import Group

        groupe = Group.objects.filter(
            name=NOM_GROUPE_BIBLIOTHECAIRES
        ).first()

        if groupe is None:
            return

        if self.role == self.Role.BIBLIOTHECAIRE:
            self.groups.add(groupe)
        else:
            self.groups.remove(groupe)

    def __str__(self):
        return self.username