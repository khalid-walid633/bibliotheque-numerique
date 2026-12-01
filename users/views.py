from django.shortcuts import render

from .decorators import personnel_requis
from .models import Utilisateur


@personnel_requis
def liste_abonnes(request):
    abonnes = Utilisateur.objects.filter(
        role=Utilisateur.Role.ABONNE
    ).order_by("username")

    return render(
        request,
        "users/liste_abonnes.html",
        {
            "abonnes": abonnes
        }
    )
