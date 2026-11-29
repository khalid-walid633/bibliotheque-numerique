
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from rest_framework_simplejwt.views import TokenBlacklistView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)
from django.views.generic import RedirectView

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

    # ======================================
    # AUTHENTIFICATION API JWT
    # ======================================

    # Connexion : obtenir access et refresh tokens
    path(
        "api/token/",
        TokenObtainPairView.as_view(),
        name="api_token_obtain_pair",
    ),

    # Renouvellement du access token
    path(
        "api/token/refresh/",
        TokenRefreshView.as_view(),
        name="api_token_refresh",
    ),

    # API REST du catalogue et des emprunts
    path("api/", include("documents.api_urls")),

    # Connexion du site web
    path(
        "connexion/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html"
        ),
        name="login",
    ),

    # Déconnexion du site web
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
    path(
    "",
    RedirectView.as_view(url="/connexion/", permanent=False),
    name="accueil",
    ),
    path(
    "api/token/blacklist/",
    TokenBlacklistView.as_view(),
    name="api_token_blacklist",
    ),
]


# Gestion des fichiers médias en développement
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
