
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views

from users.api_throttles import (
    JWTLoginView,
    JWTRefreshView,
    JWTLogoutView,
)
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
    # Renouvellement du access token
    # API REST du catalogue et des emprunts
    path("api/", include("documents.api_urls")),
    path("api/utilisateurs/", include("users.api_urls")),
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
    # ======================================
# AUTHENTIFICATION API JWT
# ======================================

    path(
        "api/token/",
        JWTLoginView.as_view(),
        name="api_token_obtain_pair",
    ),

    path(
        "api/token/refresh/",
        JWTRefreshView.as_view(),
        name="api_token_refresh",
    ),

    path(
        "api/token/blacklist/",
        JWTLogoutView.as_view(),
        name="api_token_blacklist",
    ),

    path(
    "api/notifications/",
    include("documents.api_notification_urls"),
    ),
    
]


# Gestion des fichiers médias en développement
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
