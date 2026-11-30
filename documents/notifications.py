
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone

from .models import Emprunt, Notification


Utilisateur = get_user_model()


def creer_notification(
    destinataire,
    emprunt,
    type_notification,
    titre,
    message,
):
    """
    Crée une notification sans produire de doublon.
    """

    notification, created = Notification.objects.get_or_create(
        destinataire=destinataire,
        emprunt=emprunt,
        type_notification=type_notification,
        defaults={
            "titre": titre,
            "message": message,
        },
    )

    return notification, created


def notifier_nouvelle_demande(emprunt):
    """
    Informe les administrateurs et bibliothécaires
    de la création d'une nouvelle demande.
    """

    personnel = Utilisateur.objects.filter(
        Q(role__in=["ADMIN", "BIBLIOTHECAIRE"])
        | Q(is_superuser=True),
        is_active=True,
    ).distinct()

    titre = "Nouvelle demande d'emprunt"

    message = (
        f"L'abonné {emprunt.abonne.username} "
        f"a demandé le document "
        f'"{emprunt.exemplaire.document.titre}".'
    )

    notifications_creees = 0

    for utilisateur in personnel:
        _, created = creer_notification(
            destinataire=utilisateur,
            emprunt=emprunt,
            type_notification=Notification.TypeNotification.DEMANDE,
            titre=titre,
            message=message,
        )

        if created:
            notifications_creees += 1

    return notifications_creees


def notifier_abonne(
    emprunt,
    type_notification,
    titre,
    message,
):
    """
    Envoie une notification à l'abonné concerné.
    """

    return creer_notification(
        destinataire=emprunt.abonne,
        emprunt=emprunt,
        type_notification=type_notification,
        titre=titre,
        message=message,
    )


def notifier_acceptation(emprunt):
    return notifier_abonne(
        emprunt=emprunt,
        type_notification=Notification.TypeNotification.ACCEPTEE,
        titre="Votre demande a été acceptée",
        message=(
            f"Votre demande pour le document "
            f'"{emprunt.exemplaire.document.titre}" '
            f"a été acceptée. "
            f"Date limite de retour : {emprunt.date_limite}."
        ),
    )


def notifier_refus(emprunt):
    return notifier_abonne(
        emprunt=emprunt,
        type_notification=Notification.TypeNotification.REFUSEE,
        titre="Votre demande a été refusée",
        message=(
            f"Votre demande pour le document "
            f'"{emprunt.exemplaire.document.titre}" '
            f"a été refusée."
        ),
    )


def notifier_retour(emprunt):
    return notifier_abonne(
        emprunt=emprunt,
        type_notification=Notification.TypeNotification.RETOUR,
        titre="Retour enregistré",
        message=(
            f"Le retour du document "
            f'"{emprunt.exemplaire.document.titre}" '
            f"a été enregistré avec succès."
        ),
    )


def generer_notifications_automatiques(date_reference=None):
    """
    Génère les rappels de retour et les notifications
    de retard.

    Cette fonction devra être exécutée régulièrement
    par une commande Django planifiée.
    """

    if date_reference is None:
        date_reference = timezone.localdate()

    demain = date_reference + timedelta(days=1)

    emprunts_a_rappeler = Emprunt.objects.filter(
        statut=Emprunt.Statut.EN_COURS,
        date_limite=demain,
    ).select_related(
        "abonne",
        "exemplaire__document",
    )

    rappels_crees = 0

    for emprunt in emprunts_a_rappeler:
        _, created = notifier_abonne(
            emprunt=emprunt,
            type_notification=Notification.TypeNotification.RAPPEL,
            titre="Rappel : retour de votre document demain",
            message=(
                f"Le document "
                f'"{emprunt.exemplaire.document.titre}" '
                f"doit être retourné demain, "
                f"le {emprunt.date_limite}."
            ),
        )

        if created:
            rappels_crees += 1

    emprunts_en_retard = Emprunt.objects.filter(
        statut=Emprunt.Statut.EN_COURS,
        date_limite__lt=date_reference,
    ).select_related(
        "abonne",
        "exemplaire__document",
    )

    retards_crees = 0

    for emprunt in emprunts_en_retard:
        _, created = notifier_abonne(
            emprunt=emprunt,
            type_notification=Notification.TypeNotification.RETARD,
            titre="Document en retard",
            message=(
                f"Le document "
                f'"{emprunt.exemplaire.document.titre}" '
                f"aurait dû être retourné le "
                f"{emprunt.date_limite}. "
                f"Merci de régulariser votre emprunt."
            ),
        )

        if created:
            retards_crees += 1

    return {
        "rappels_crees": rappels_crees,
        "retards_crees": retards_crees,
    }
