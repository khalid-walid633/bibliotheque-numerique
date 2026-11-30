
from datetime import date

from django.core.management.base import BaseCommand, CommandError

from documents.notifications import generer_notifications_automatiques


class Command(BaseCommand):

    help = (
        "Génère les rappels de retour et les notifications "
        "pour les emprunts en retard."
    )

    def add_arguments(self, parser):

        parser.add_argument(
            "--date",
            type=str,
            help="Date de référence au format AAAA-MM-JJ.",
        )

    def handle(self, *args, **options):

        date_argument = options.get("date")

        date_reference = None

        if date_argument:

            try:
                date_reference = date.fromisoformat(date_argument)

            except ValueError:
                raise CommandError(
                    "Date invalide. Utilisez le format AAAA-MM-JJ."
                )

        resultat = generer_notifications_automatiques(
            date_reference=date_reference
        )

        rappels = resultat["rappels_crees"]
        retards = resultat["retards_crees"]

        self.stdout.write(
            self.style.SUCCESS(
                "Notification generation completed."
            )
        )

        self.stdout.write(
            f"Reminders created: {rappels}"
        )

        self.stdout.write(
            f"Overdue notifications created: {retards}"
        )

        self.stdout.write(
            f"Total: {rappels + retards}"
        )
