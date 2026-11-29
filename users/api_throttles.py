
from rest_framework.throttling import ScopedRateThrottle

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenBlacklistView,
)


class JWTLoginView(TokenObtainPairView):
    """
    Limite les tentatives de connexion JWT.
    """

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "jwt_login"


class JWTRefreshView(TokenRefreshView):
    """
    Limite les demandes de renouvellement des tokens.
    """

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "jwt_refresh"


class JWTLogoutView(TokenBlacklistView):
    """
    Limite les demandes de déconnexion JWT.
    """

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "jwt_logout"
