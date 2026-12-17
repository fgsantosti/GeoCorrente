"""Rotas da API sob /api/v1, conforme docs/API.md."""
from django.urls import path

from . import views

app_name = "mapeamento"

urlpatterns = [
    # Públicas
    path("registros/", views.RegistrosPublicosView.as_view(), name="registros"),
    path("registros/<uuid:pk>/", views.RegistroPublicoDetailView.as_view(), name="registro"),
    path("municipios/", views.MunicipiosView.as_view(), name="municipios"),
    # Autenticação
    path("auth/login/", views.login_view, name="login"),
    path("auth/logout/", views.logout_view, name="logout"),
    path("auth/me/", views.me_view, name="me"),
    # Moderação
    path("moderacao/registros/", views.ModeracaoRegistrosView.as_view(), name="moderacao-registros"),
    path(
        "moderacao/registros/<uuid:pk>/",
        views.ModeracaoRegistroDetailView.as_view(),
        name="moderacao-registro",
    ),
    path(
        "moderacao/registros/<uuid:pk>/aprovar/",
        views.AprovarView.as_view(),
        name="moderacao-aprovar",
    ),
    path(
        "moderacao/registros/<uuid:pk>/rejeitar/",
        views.RejeitarView.as_view(),
        name="moderacao-rejeitar",
    ),
    path(
        "moderacao/registros/<uuid:pk>/reabrir/",
        views.ReabrirView.as_view(),
        name="moderacao-reabrir",
    ),
    path(
        "moderacao/registros/<uuid:pk>/duplicatas/",
        views.DuplicatasView.as_view(),
        name="moderacao-duplicatas",
    ),
    path(
        "moderacao/registros/<uuid:pk>/historico/",
        views.HistoricoView.as_view(),
        name="moderacao-historico",
    ),
    path("moderacao/fotos/<uuid:pk>/", views.ModeracaoFotoView.as_view(), name="moderacao-foto"),
    # Relatórios
    path("relatorios/estatisticas/", views.EstatisticasView.as_view(), name="estatisticas"),
    path("relatorios/registros.csv", views.RegistrosCsvView.as_view(), name="relatorio-csv"),
    path("relatorios/consolidado.pdf", views.ConsolidadoPdfView.as_view(), name="relatorio-pdf"),
]
