"""Painel de moderação no admin do Django.

O moderador revisa os pontos enviados pela população e decide pelo ciclo
Aprovar / Rejeitar / Reabrir. As decisões passam pelos métodos do modelo, que
registram o histórico e preenchem quem moderou e quando — por isso os campos de
moderação ficam somente leitura no formulário, e a mudança de status é feita
pelas ações, nunca editando o campo à mão.
"""
from django.contrib import admin, messages
from django.contrib.gis.admin import GISModelAdmin
from django.core.exceptions import ValidationError
from django.template.response import TemplateResponse
from django.utils.html import format_html

from .models import FotoRegistro, HistoricoModeracao, Municipio, Registro


class FotoInline(admin.TabularInline):
    model = FotoRegistro
    extra = 0
    fields = ("miniatura", "imagem", "legenda")
    readonly_fields = ("miniatura",)

    @admin.display(description="prévia")
    def miniatura(self, obj):
        if obj.pk and obj.imagem:
            return format_html(
                '<img src="{}" style="max-height:120px;border-radius:4px" />', obj.imagem.url
            )
        return "—"


class HistoricoInline(admin.TabularInline):
    model = HistoricoModeracao
    extra = 0
    can_delete = False
    fields = ("criado_em", "status_anterior", "status_novo", "moderador", "observacao")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Registro)
class RegistroAdmin(GISModelAdmin):
    list_display = ("rotulo", "categoria", "status", "municipio", "criado_em")
    list_filter = ("status", "categoria")
    search_fields = ("ponto_referencia", "descricao", "nome_parque")
    date_hierarchy = "criado_em"
    ordering = ("-criado_em",)
    inlines = (FotoInline, HistoricoInline)
    actions = ("aprovar", "rejeitar", "reabrir")
    readonly_fields = (
        "status",
        "motivo_rejeicao",
        "duplicata_de",
        "moderado_por",
        "moderado_em",
        "criado_em",
        "atualizado_em",
    )

    def get_queryset(self, request):
        return super().get_queryset(request).com_municipio()

    @admin.display(description="registro")
    def rotulo(self, obj):
        return str(obj)

    @admin.display(description="município")
    def municipio(self, obj):
        nome = getattr(obj, "municipio_nome", None)
        uf = getattr(obj, "municipio_uf", None)
        return f"{nome}/{uf}" if nome else "—"

    # -- Ações de moderação ------------------------------------------------- #
    @admin.action(description="Aprovar os registros selecionados")
    def aprovar(self, request, queryset):
        total = 0
        for registro in queryset:
            registro.aprovar(request.user)
            total += 1
        self.message_user(request, f"{total} registro(s) aprovado(s) e publicado(s) no mapa.", messages.SUCCESS)

    @admin.action(description="Reabrir (volta à fila e sai do mapa)")
    def reabrir(self, request, queryset):
        total = 0
        for registro in queryset:
            registro.reabrir(request.user)
            total += 1
        self.message_user(request, f"{total} registro(s) devolvido(s) à fila.", messages.SUCCESS)

    @admin.action(description="Rejeitar (pede o motivo)")
    def rejeitar(self, request, queryset):
        if "aplicar" in request.POST:
            motivo = (request.POST.get("motivo") or "").strip()
            if not motivo:
                self.message_user(request, "Informe o motivo da rejeição.", messages.ERROR)
            else:
                total = 0
                for registro in queryset:
                    try:
                        registro.rejeitar(request.user, motivo)
                        total += 1
                    except ValidationError as erro:
                        self.message_user(request, f"{registro}: {erro.messages[0]}", messages.ERROR)
                if total:
                    self.message_user(request, f"{total} registro(s) rejeitado(s).", messages.SUCCESS)
                return None

        contexto = {
            **self.admin_site.each_context(request),
            "title": "Rejeitar registros",
            "registros": queryset,
            "selecionados": request.POST.getlist(admin.helpers.ACTION_CHECKBOX_NAME),
            "opts": self.model._meta,
        }
        return TemplateResponse(request, "admin/mapeamento/rejeitar.html", contexto)


@admin.register(Municipio)
class MunicipioAdmin(admin.ModelAdmin):
    list_display = ("nome", "uf", "codigo_ibge")
    search_fields = ("nome", "codigo_ibge")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
