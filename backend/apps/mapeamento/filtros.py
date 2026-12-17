"""Filtros compartilhados pelas rotas públicas, de moderação e de relatórios.

Centralizar aqui garante que o mapa, a fila de moderação e o relatório
interpretem ``categoria``, ``municipio`` e ``bbox`` da mesma forma, conforme
descrito em docs/API.md.
"""
from datetime import date

from django.contrib.gis.geos import Polygon
from django.db.models import Q
from rest_framework.exceptions import ValidationError

from .models import Categoria


def _lista(valor):
    return [item.strip() for item in (valor or "").split(",") if item.strip()]


def aplicar_categoria(qs, params):
    categoria = (params.get("categoria") or "").strip()
    if not categoria:
        return qs
    if categoria not in Categoria.values:
        raise ValidationError({"categoria": ["Categoria inválida."]})
    return qs.filter(categoria=categoria)


def aplicar_municipio(qs, params):
    codigos = _lista(params.get("municipio"))
    if not codigos:
        return qs
    # com_municipio() anota o código de cada ponto a partir dos limites do IBGE.
    return qs.com_municipio().filter(municipio_codigo__in=codigos)


def aplicar_bbox(qs, params):
    bruto = (params.get("bbox") or "").strip()
    if not bruto:
        return qs
    partes = _lista(bruto)
    if len(partes) != 4:
        raise ValidationError({"bbox": ["Use oeste,sul,leste,norte em graus decimais."]})
    try:
        oeste, sul, leste, norte = (float(parte) for parte in partes)
    except ValueError as erro:
        raise ValidationError({"bbox": ["Coordenadas inválidas."]}) from erro
    caixa = Polygon.from_bbox((oeste, sul, leste, norte))
    caixa.srid = 4326
    return qs.filter(localizacao__intersects=caixa)


def _data(params, chave):
    bruto = (params.get(chave) or "").strip()
    if not bruto:
        return None
    try:
        return date.fromisoformat(bruto)
    except ValueError as erro:
        raise ValidationError({chave: ["Use o formato AAAA-MM-DD."]}) from erro


def aplicar_periodo(qs, params, campo="criado_em", de="de", ate="ate"):
    inicio = _data(params, de)
    fim = _data(params, ate)
    if inicio:
        qs = qs.filter(**{f"{campo}__date__gte": inicio})
    if fim:
        qs = qs.filter(**{f"{campo}__date__lte": fim})
    return qs


def aplicar_busca(qs, params):
    termo = (params.get("busca") or "").strip()
    if not termo:
        return qs
    return qs.filter(
        Q(ponto_referencia__icontains=termo)
        | Q(descricao__icontains=termo)
        | Q(nome_parque__icontains=termo)
        | Q(estrutura__icontains=termo)
    )


def aplicar_filtros_mapa(qs, params):
    """Filtros comuns ao mapa público: categoria, bbox e situação de uso."""
    qs = aplicar_categoria(qs, params)
    qs = aplicar_bbox(qs, params)

    em_uso = (params.get("em_uso") or "").strip().lower()
    if em_uso in {"true", "1", "sim"}:
        qs = qs.filter(em_uso=True)
    elif em_uso in {"false", "0", "nao", "não"}:
        qs = qs.filter(em_uso=False)

    funcionamento = (params.get("status_funcionamento") or "").strip().upper()
    if funcionamento:
        qs = qs.filter(status_funcionamento=funcionamento)
    return qs
