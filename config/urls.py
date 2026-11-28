
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)


urlpatterns = [

    # Administration Django
    path("admin/", admin.site.urls),

    # Documentation OpenAPI
    path(
        "api/schema/",
        SpectacularAPIView.as_view(),
        name="schema",
    ),

    # Interface Swagger
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),

    # Interface ReDoc
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),

    # API REST du catalogue
    path("api/", include("documents.api_urls")),

    # Connexion
    path(
        "connexion/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html"
        ),
        name="login",
    ),

    # Déconnexion
    path(
        "deconnexion/",
        auth_views.LogoutView.as_view(
            next_page="login"
        ),
        name="logout",
    ),

    # Pages de la bibliothèque
    path("", include("documents.urls")),

    # Gestion des utilisateurs
    path("utilisateurs/", include("users.urls")),
]


# Gestion des fichiers médias en développement
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
