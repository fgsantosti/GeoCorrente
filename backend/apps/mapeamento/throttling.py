"""Limites por IP para o envio público e para o login.

As taxas vêm de ``DEFAULT_THROTTLE_RATES`` em settings. Ao estourar o limite, o
DRF responde 429 com ``{"detail": ...}``, como previsto em docs/API.md.
"""
from rest_framework.throttling import SimpleRateThrottle


class _PorIp(SimpleRateThrottle):
    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class EnvioRegistroThrottle(_PorIp):
    scope = "envio_registro"


class LoginThrottle(_PorIp):
    scope = "login"
