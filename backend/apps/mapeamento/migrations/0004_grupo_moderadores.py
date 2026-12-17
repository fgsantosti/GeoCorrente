"""Cria o grupo ``moderadores`` já com as permissões do painel de moderação.

Sem isso, um moderador entra no admin (é membro da equipe), mas não enxerga a
seção Registros, porque o painel do Django usa permissões de modelo. A migração
também garante que as permissões existam mesmo em uma instalação nova, quando
ainda não foram criadas pelo sinal ``post_migrate``.
"""
from django.contrib.auth.management import create_permissions
from django.db import migrations

GRUPO = "moderadores"

# Moderar = ver e corrigir registros, ajustar legendas e remover fotos impróprias,
# além de consultar histórico e municípios. Não inclui apagar registros: a
# rejeição preserva o histórico, como pede docs/API.md.
PERMISSOES = [
    "view_registro",
    "change_registro",
    "view_fotoregistro",
    "change_fotoregistro",
    "delete_fotoregistro",
    "view_historicomoderacao",
    "view_municipio",
]


def criar_grupo(apps, schema_editor):
    from django.apps import apps as apps_reais

    # Garante que as permissões de cada modelo existam neste ponto da migração.
    for app_config in apps_reais.get_app_configs():
        create_permissions(app_config, verbosity=0)

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    grupo, _ = Group.objects.get_or_create(name=GRUPO)
    permissoes = Permission.objects.filter(
        content_type__app_label="mapeamento", codename__in=PERMISSOES
    )
    grupo.permissions.set(permissoes)


def remover_grupo(apps, schema_editor):
    # Mantém o grupo (pode ter usuários), apenas retira as permissões.
    Group = apps.get_model("auth", "Group")
    grupo = Group.objects.filter(name=GRUPO).first()
    if grupo:
        grupo.permissions.clear()


class Migration(migrations.Migration):

    dependencies = [
        ("mapeamento", "0003_carregar_municipios"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [migrations.RunPython(criar_grupo, remover_grupo)]
