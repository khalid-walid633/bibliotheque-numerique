from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden


def _role_requis(test, message):
    """Fabrique un décorateur : connexion obligatoire + test de rôle."""

    def decorateur(vue):
        @wraps(vue)
        @login_required
        def enveloppe(request, *args, **kwargs):
            if not test(request.user):
                return HttpResponseForbidden(message)
            return vue(request, *args, **kwargs)

        return enveloppe

    return decorateur


# Pages réservées à l'administrateur ou au bibliothécaire
personnel_requis = _role_requis(
    lambda u: u.est_personnel,
    "Accès réservé au personnel de la bibliothèque.",
)

# Pages réservées à l'administrateur seulement
admin_requis = _role_requis(
    lambda u: u.est_admin,
    "Accès réservé à l'administrateur.",
)

# Pages réservées aux abonnés (demander, consulter ses emprunts...)
abonne_requis = _role_requis(
    lambda u: u.est_abonne,
    "Accès réservé aux abonnés.",
)
