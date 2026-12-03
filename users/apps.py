from django.apps import AppConfig
from django.db.models.signals import post_migrate


def creer_groupe_bibliothecaires(sender, **kwargs):
    """
    Apres les migrations, cree le groupe des bibliothecaires avec les
    droits de gestion du catalogue (documents, exemplaires, categories).
    """
    if sender.label != "documents":
        return

    from django.contrib.auth.models import Group, Permission

    from .models import NOM_GROUPE_BIBLIOTHECAIRES

    droits = [
        f"{action}_{modele}"
        for modele in ("document", "exemplaire", "categorie")
        for action in ("add", "change", "delete", "view")
    ]

    groupe, _ = Group.objects.get_or_create(
        name=NOM_GROUPE_BIBLIOTHECAIRES
    )
    groupe.permissions.set(
        Permission.objects.filter(
            content_type__app_label="documents",
            codename__in=droits,
        )
    )


class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'users'

    def ready(self):
        post_migrate.connect(
            creer_groupe_bibliothecaires,
            dispatch_uid="creer_groupe_bibliothecaires",
        )
