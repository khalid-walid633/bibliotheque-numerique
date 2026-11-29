
from django.urls import path

from .api_views import (
    InscriptionAPIView,
    ProfilAPIView,
    UtilisateurListAPIView,
    UtilisateurDetailAPIView,
)


urlpatterns = [
    path(
        "inscription/",
        InscriptionAPIView.as_view(),
        name="api_inscription",
    ),

    path(
        "profil/",
        ProfilAPIView.as_view(),
        name="api_profil",
    ),

    path(
        "",
        UtilisateurListAPIView.as_view(),
        name="api_utilisateurs",
    ),

    path(
        "<int:pk>/",
        UtilisateurDetailAPIView.as_view(),
        name="api_utilisateur_detail",
    ),
]
