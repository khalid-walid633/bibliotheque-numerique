
from django.urls import path

from .api_views import (
    DocumentListAPIView,
    DocumentDetailAPIView,
)

from .api_emprunt_views import (
    EmpruntListAPIView,
    EmpruntCreateAPIView,
    EmpruntDetailAPIView,
    AccepterEmpruntAPIView,
    RefuserEmpruntAPIView,
    RetourEmpruntAPIView,
)


urlpatterns = [

    # =====================================
    # API CATALOGUE
    # =====================================

    path(
        "documents/",
        DocumentListAPIView.as_view(),
        name="api_documents",
    ),

    path(
        "documents/<int:pk>/",
        DocumentDetailAPIView.as_view(),
        name="api_document_detail",
    ),


    # =====================================
    # API EMPRUNTS
    # =====================================

    path(
        "emprunts/",
        EmpruntListAPIView.as_view(),
        name="api_emprunts",
    ),

    path(
        "emprunts/demander/",
        EmpruntCreateAPIView.as_view(),
        name="api_demander_emprunt",
    ),

    path(
        "emprunts/<int:pk>/",
        EmpruntDetailAPIView.as_view(),
        name="api_emprunt_detail",
    ),

    path(
        "emprunts/<int:pk>/accepter/",
        AccepterEmpruntAPIView.as_view(),
        name="api_accepter_emprunt",
    ),

    path(
        "emprunts/<int:pk>/refuser/",
        RefuserEmpruntAPIView.as_view(),
        name="api_refuser_emprunt",
    ),

    path(
        "emprunts/<int:pk>/retour/",
        RetourEmpruntAPIView.as_view(),
        name="api_retour_emprunt",
    ),
]
