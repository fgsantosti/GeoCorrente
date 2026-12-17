"""Perfis de acesso da API.

Moderador é o usuário autenticado do grupo ``moderadores``. O superusuário
também passa, para que o administrador criado no primeiro acesso possa moderar
sem depender do grupo.
"""
from rest_framework.permissions import BasePermission

GRUPO_MODERADORES = "moderadores"


def eh_moderador(usuario):
    return bool(
        usuario
        and usuario.is_authenticated
        and (usuario.is_superuser or usuario.groups.filter(name=GRUPO_MODERADORES).exists())
    )


class IsModerador(BasePermission):
    message = "Acesso restrito aos moderadores."

    def has_permission(self, request, view):
        return eh_moderador(request.user)
