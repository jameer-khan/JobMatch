from rest_framework.throttling import AnonRateThrottle


class LoginRateThrottle(AnonRateThrottle):
    """Limits token-login attempts per IP to slow down password guessing."""
    scope = 'login'
