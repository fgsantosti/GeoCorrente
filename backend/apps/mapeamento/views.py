"""Views da API REST do GeoCorrente (prefixo /api/v1).

Organização por perfil de acesso, como em docs/API.md: rotas públicas,
autenticação, moderação e relatórios.
"""
import csv

from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count
from django.http import HttpResponse
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import filtros
from .throttling import EnvioRegistroThrottle, LoginThrottle
from .models import (
    Categoria,
    FotoRegistro,
    Municipio,
    Registro,
    StatusFuncionamento,
    StatusModeracao,
)
from .permissions import IsModerador
from .serializers import (
    MAXIMO_FOTOS,
    FotoLegendaSerializer,
    HistoricoSerializer,
    RegistroCreateSerializer,
    RegistroEdicaoSerializer,
    RegistroModeracaoSerializer,
    colecao_geojson,
    validar_conteudo_da_foto,
)


# --------------------------------------------------------------------------- #
# Rotas públicas
# --------------------------------------------------------------------------- #
class RegistrosPublicosView(APIView):
    """GET lista o mapa em GeoJSON; POST recebe um envio do público."""

    # Rota totalmente pública: sem autenticação, o envio (POST) não passa pela
    # verificação de CSRF que a autenticação por sessão exigiria.
    authentication_classes = []
    permission_classes = [AllowAny]

    def get_throttles(self):
        # Só o envio tem limite por IP; a leitura do mapa é livre.
        if self.request.method == "POST":
            return [EnvioRegistroThrottle()]
        return []

    def get(self, request):
        qs = Registro.objects.publicos().prefetch_related("fotos").order_by("-criado_em")
        qs = filtros.aplicar_filtros_mapa(qs, request.query_params)
        return Response(colecao_geojson(qs))

    def post(self, request):
        fotos = request.FILES.getlist("fotos")
        if len(fotos) > MAXIMO_FOTOS:
            raise ValidationError({"fotos": [f"Envie no máximo {MAXIMO_FOTOS} fotos."]})
        for foto in fotos:
            validar_conteudo_da_foto(foto)

        serializer = RegistroCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            registro = serializer.save()
            for arquivo in fotos:
                foto = FotoRegistro(registro=registro, imagem=arquivo)
                try:
                    foto.full_clean(exclude=["registro"])
                except DjangoValidationError as erro:
                    raise ValidationError({"fotos": erro.messages}) from erro
                foto.save()

        return Response(
            {"id": str(registro.id), "status": registro.status},
            status=status.HTTP_201_CREATED,
        )


class RegistroPublicoDetailView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, pk):
        registro = (
            Registro.objects.publicos().prefetch_related("fotos").filter(pk=pk).first()
        )
        if registro is None:
            raise NotFound("Registro não encontrado.")
        from .serializers import RegistroGeoJSONSerializer

        return Response(RegistroGeoJSONSerializer(registro).data)


class MunicipiosView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        municipios = Municipio.objects.values("codigo_ibge", "nome", "uf")
        return Response(list(municipios))


# --------------------------------------------------------------------------- #
# Autenticação
# --------------------------------------------------------------------------- #
def _dados_do_usuario(usuario):
    return {
        "id": usuario.id,
        "usuario": usuario.get_username(),
        "nome": usuario.get_full_name() or usuario.get_username(),
        "email": usuario.email,
        "grupos": list(usuario.groups.values_list("name", flat=True)),
        "is_superuser": usuario.is_superuser,
    }


@api_view(["POST"])
@authentication_classes([])  # login é por token; sem sessão, não há verificação de CSRF
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login_view(request):
    usuario = authenticate(
        request,
        username=request.data.get("usuario") or request.data.get("username"),
        password=request.data.get("senha") or request.data.get("password"),
    )
    if usuario is None or not usuario.is_active:
        return Response(
            {"detail": "Usuário ou senha inválidos."}, status=status.HTTP_401_UNAUTHORIZED
        )
    token, _ = Token.objects.get_or_create(user=usuario)
    return Response({"token": token.key, "usuario": _dados_do_usuario(usuario)})


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def logout_view(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def me_view(request):
    return Response(_dados_do_usuario(request.user))


# --------------------------------------------------------------------------- #
# Moderação
# --------------------------------------------------------------------------- #
class PaginacaoModeracao(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class ModeracaoRegistrosView(APIView):
    permission_classes = [IsModerador]

    def get(self, request):
        qs = Registro.objects.com_municipio().prefetch_related("fotos").order_by("-criado_em")

        status_param = (request.query_params.get("status") or "").strip().upper()
        if status_param:
            if status_param not in StatusModeracao.values:
                raise ValidationError({"status": ["Status inválido."]})
            qs = qs.filter(status=status_param)

        qs = filtros.aplicar_categoria(qs, request.query_params)
        qs = filtros.aplicar_municipio(qs, request.query_params)
        qs = filtros.aplicar_bbox(qs, request.query_params)
        qs = filtros.aplicar_busca(qs, request.query_params)
        qs = filtros.aplicar_periodo(
            qs, request.query_params, de="criado_de", ate="criado_ate"
        )

        paginador = PaginacaoModeracao()
        pagina = paginador.paginate_queryset(qs, request, view=self)
        serializer = RegistroModeracaoSerializer(pagina, many=True)
        return paginador.get_paginated_response(serializer.data)


def _registro_moderacao(pk):
    registro = Registro.objects.com_municipio().filter(pk=pk).first()
    if registro is None:
        raise NotFound("Registro não encontrado.")
    return registro


class ModeracaoRegistroDetailView(APIView):
    permission_classes = [IsModerador]

    def get(self, request, pk):
        return Response(RegistroModeracaoSerializer(_registro_moderacao(pk)).data)

    def patch(self, request, pk):
        registro = _registro_moderacao(pk)
        serializer = RegistroEdicaoSerializer(registro, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(RegistroModeracaoSerializer(_registro_moderacao(pk)).data)


class AprovarView(APIView):
    permission_classes = [IsModerador]

    def post(self, request, pk):
        registro = _registro_moderacao(pk)
        registro.aprovar(request.user, (request.data.get("observacao") or "").strip())
        return Response(RegistroModeracaoSerializer(_registro_moderacao(pk)).data)


class RejeitarView(APIView):
    permission_classes = [IsModerador]

    def post(self, request, pk):
        registro = _registro_moderacao(pk)
        duplicata = None
        duplicata_id = request.data.get("duplicata_de")
        if duplicata_id:
            duplicata = Registro.objects.filter(pk=duplicata_id).first()
            if duplicata is None:
                raise ValidationError({"duplicata_de": ["Registro não encontrado."]})
        try:
            registro.rejeitar(request.user, request.data.get("motivo"), duplicata)
        except DjangoValidationError as erro:
            raise ValidationError(getattr(erro, "message_dict", {"detail": erro.messages}))
        return Response(RegistroModeracaoSerializer(_registro_moderacao(pk)).data)


class ReabrirView(APIView):
    permission_classes = [IsModerador]

    def post(self, request, pk):
        registro = _registro_moderacao(pk)
        registro.reabrir(request.user, (request.data.get("observacao") or "").strip())
        return Response(RegistroModeracaoSerializer(_registro_moderacao(pk)).data)


class DuplicatasView(APIView):
    permission_classes = [IsModerador]

    def get(self, request, pk):
        registro = _registro_moderacao(pk)
        try:
            raio = int(request.query_params.get("raio", 100))
        except ValueError as erro:
            raise ValidationError({"raio": ["Informe o raio em metros."]}) from erro
        proximos = registro.possiveis_duplicatas(raio).com_municipio().prefetch_related("fotos")
        return Response(RegistroModeracaoSerializer(proximos, many=True).data)


class HistoricoView(APIView):
    permission_classes = [IsModerador]

    def get(self, request, pk):
        registro = _registro_moderacao(pk)
        return Response(HistoricoSerializer(registro.historico.all(), many=True).data)


class ModeracaoFotoView(APIView):
    permission_classes = [IsModerador]

    def patch(self, request, pk):
        foto = get_object_or_404(FotoRegistro, pk=pk)
        serializer = FotoLegendaSerializer(foto, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        foto = get_object_or_404(FotoRegistro, pk=pk)
        foto.imagem.delete(save=False)
        foto.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# --------------------------------------------------------------------------- #
# Relatórios (apenas registros APROVADOS)
# --------------------------------------------------------------------------- #
def _base_relatorio(params):
    qs = Registro.objects.publicos().com_municipio()
    qs = filtros.aplicar_categoria(qs, params)
    qs = filtros.aplicar_municipio(qs, params)
    qs = filtros.aplicar_periodo(qs, params, de="de", ate="ate")
    return qs


class EstatisticasView(APIView):
    permission_classes = [IsModerador]

    def get(self, request):
        qs = _base_relatorio(request.query_params)
        por_categoria = {
            linha["categoria"]: linha["total"]
            for linha in qs.values("categoria").annotate(total=Count("id"))
        }
        por_municipio = [
            {
                "codigo_ibge": linha["municipio_codigo"],
                "nome": linha["municipio_nome"],
                "uf": linha["municipio_uf"],
                "total": linha["total"],
            }
            for linha in qs.values(
                "municipio_codigo", "municipio_nome", "municipio_uf"
            ).annotate(total=Count("id")).order_by("municipio_nome")
        ]
        situacao = {
            "cemiterios_em_uso": qs.filter(
                categoria=Categoria.CEMITERIO, em_uso=True
            ).count(),
            "cemiterios_sem_uso": qs.filter(
                categoria=Categoria.CEMITERIO, em_uso=False
            ).count(),
            "cemiterios_nao_informado": qs.filter(
                categoria=Categoria.CEMITERIO, em_uso__isnull=True
            ).count(),
            "parques_ativos": qs.filter(
                categoria=Categoria.PARQUE_VAQUEJADA,
                status_funcionamento=StatusFuncionamento.ATIVO,
            ).count(),
            "parques_inativos": qs.filter(
                categoria=Categoria.PARQUE_VAQUEJADA,
                status_funcionamento=StatusFuncionamento.INATIVO,
            ).count(),
        }
        return Response(
            {
                "total": qs.count(),
                "por_categoria": por_categoria,
                "por_situacao": situacao,
                "por_municipio": por_municipio,
            }
        )


class RegistrosCsvView(APIView):
    permission_classes = [IsModerador]

    def get(self, request):
        qs = _base_relatorio(request.query_params).order_by("municipio_nome", "criado_em")
        resposta = HttpResponse(content_type="text/csv; charset=utf-8")
        resposta["Content-Disposition"] = 'attachment; filename="registros.csv"'
        resposta.write("﻿")  # BOM, para o Excel reconhecer o UTF-8
        escritor = csv.writer(resposta)
        escritor.writerow(
            [
                "id",
                "categoria",
                "municipio",
                "uf",
                "latitude",
                "longitude",
                "ponto_referencia",
                "nome_parque",
                "em_uso",
                "status_funcionamento",
                "criado_em",
            ]
        )
        for r in qs:
            escritor.writerow(
                [
                    r.id,
                    r.get_categoria_display(),
                    r.municipio_nome or "",
                    r.municipio_uf or "",
                    f"{r.latitude:.6f}",
                    f"{r.longitude:.6f}",
                    r.ponto_referencia,
                    r.nome_parque,
                    {True: "Sim", False: "Não"}.get(r.em_uso, ""),
                    r.get_status_funcionamento_display() if r.status_funcionamento else "",
                    r.criado_em.date().isoformat(),
                ]
            )
        return resposta


class ConsolidadoPdfView(APIView):
    permission_classes = [IsModerador]

    def get(self, request):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import (
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )

        from io import BytesIO

        qs = _base_relatorio(request.query_params).order_by("municipio_nome", "categoria")
        estilos = getSampleStyleSheet()
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            title="GeoCorrente - Relatório consolidado",
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
        )

        elementos = [
            Paragraph("GeoCorrente — Relatório consolidado", estilos["Title"]),
            Paragraph(
                "Registros aprovados de cemitérios informais e parques de vaquejada.",
                estilos["Normal"],
            ),
            Spacer(1, 8 * mm),
        ]

        # Resumo por município e categoria.
        resumo = {}
        for linha in qs.values("municipio_nome", "categoria").annotate(total=Count("id")):
            nome = linha["municipio_nome"] or "Não identificado"
            resumo.setdefault(nome, {Categoria.CEMITERIO: 0, Categoria.PARQUE_VAQUEJADA: 0})
            resumo[nome][linha["categoria"]] = linha["total"]

        dados = [["Município", "Cemitérios", "Parques de vaquejada", "Total"]]
        for nome in sorted(resumo):
            c = resumo[nome][Categoria.CEMITERIO]
            p = resumo[nome][Categoria.PARQUE_VAQUEJADA]
            dados.append([nome, str(c), str(p), str(c + p)])
        dados.append(["Total", "", "", str(qs.count())])

        tabela = Table(dados, hAlign="LEFT")
        tabela.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4b43")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#eef3f2")]),
                    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elementos.append(tabela)

        doc.build(elementos)
        pdf = buffer.getvalue()
        buffer.close()

        resposta = HttpResponse(pdf, content_type="application/pdf")
        resposta["Content-Disposition"] = 'inline; filename="consolidado.pdf"'
        return resposta
