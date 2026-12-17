"""Serializers da API.

Há três visões do mesmo registro:

- pública, em GeoJSON, sem nenhum dado de moderação;
- de escrita pública, que monta o ponto, chama ``full_clean()`` e nunca aceita
  campos de moderação vindos do cliente;
- de moderação, que expõe o ciclo de revisão para o grupo ``moderadores``.
"""
from django.conf import settings
from django.contrib.gis.geos import Point
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers
from rest_framework.exceptions import ValidationError as DRFValidationError

from .models import (
    Categoria,
    FotoRegistro,
    HistoricoModeracao,
    Registro,
    StatusFuncionamento,
    StatusModeracao,
)

MAXIMO_FOTOS = 5
FORMATOS_PILLOW = {"JPEG", "PNG", "WEBP"}


def url_midia(campo_arquivo):
    """URL da foto como caminho relativo (/media/...), para passar pelo proxy."""
    if not campo_arquivo:
        return None
    url = campo_arquivo.url
    return url if url.startswith("/") else "/" + url


def erros_para_drf(exc):
    """Converte um ValidationError do Django no formato por campo do DRF."""
    if hasattr(exc, "message_dict"):
        return exc.message_dict
    return {"non_field_errors": list(exc.messages)}


def validar_conteudo_da_foto(arquivo):
    """Confere o conteúdo com Pillow, sem confiar na extensão do arquivo."""
    try:
        imagem = Image.open(arquivo)
        formato = imagem.format
        imagem.verify()
    except (UnidentifiedImageError, OSError) as erro:
        raise DRFValidationError(
            {"fotos": ["Envie imagens JPG, PNG ou WebP válidas."]}
        ) from erro
    finally:
        arquivo.seek(0)
    if formato not in FORMATOS_PILLOW:
        raise DRFValidationError({"fotos": ["Formato de imagem não aceito."]})


# --------------------------------------------------------------------------- #
# Fotos
# --------------------------------------------------------------------------- #
class FotoPublicaSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = FotoRegistro
        fields = ["id", "url", "legenda"]

    def get_url(self, obj):
        return url_midia(obj.imagem)


class FotoModeracaoSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = FotoRegistro
        fields = ["id", "url", "legenda", "criado_em"]
        read_only_fields = ["id", "url", "criado_em"]

    def get_url(self, obj):
        return url_midia(obj.imagem)


# --------------------------------------------------------------------------- #
# Leitura pública (GeoJSON)
# --------------------------------------------------------------------------- #
class RegistroGeoJSONSerializer(serializers.BaseSerializer):
    """Serializa um registro aprovado como Feature GeoJSON.

    Expõe apenas o que o mapa mostra: nunca status, motivo da rejeição,
    duplicata ou dados do moderador.
    """

    def to_representation(self, obj):
        return {
            "type": "Feature",
            "id": str(obj.id),
            "geometry": {
                "type": "Point",
                "coordinates": [obj.longitude, obj.latitude],
            },
            "properties": {
                "categoria": obj.categoria,
                "ponto_referencia": obj.ponto_referencia,
                "descricao": obj.descricao,
                "area_estimada_m2": obj.area_estimada_m2,
                "em_uso": obj.em_uso,
                "nome_parque": obj.nome_parque or None,
                "status_funcionamento": obj.status_funcionamento or None,
                "capacidade_publico": obj.capacidade_publico,
                "estrutura": obj.estrutura or None,
                "fotos": [
                    {"id": str(foto.id), "url": url_midia(foto.imagem), "legenda": foto.legenda}
                    for foto in obj.fotos.all()
                ],
                "criado_em": timezone.localtime(obj.criado_em).isoformat(),
            },
        }


def colecao_geojson(registros):
    serializer = RegistroGeoJSONSerializer(registros, many=True)
    return {"type": "FeatureCollection", "features": serializer.data}


# --------------------------------------------------------------------------- #
# Escrita pública
# --------------------------------------------------------------------------- #
class RegistroCreateSerializer(serializers.Serializer):
    """Recebe um registro do público e o salva sempre como PENDENTE.

    Campos de moderação não existem aqui, então são ignorados mesmo que o
    cliente os envie. As regras do modelo são aplicadas por ``full_clean()``.
    """

    categoria = serializers.ChoiceField(choices=Categoria.choices)
    latitude = serializers.FloatField(write_only=True)
    longitude = serializers.FloatField(write_only=True)
    ponto_referencia = serializers.CharField(max_length=255)
    descricao = serializers.CharField()

    area_estimada_m2 = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    em_uso = serializers.BooleanField(required=False, allow_null=True)

    nome_parque = serializers.CharField(max_length=160, required=False, allow_blank=True)
    status_funcionamento = serializers.ChoiceField(
        choices=StatusFuncionamento.choices, required=False, allow_blank=True
    )
    capacidade_publico = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    estrutura = serializers.CharField(required=False, allow_blank=True)

    def validate_latitude(self, valor):
        if not -90 <= valor <= 90:
            raise serializers.ValidationError("Latitude fora do intervalo.")
        return valor

    def validate_longitude(self, valor):
        if not -180 <= valor <= 180:
            raise serializers.ValidationError("Longitude fora do intervalo.")
        return valor

    def create(self, dados):
        latitude = dados.pop("latitude")
        longitude = dados.pop("longitude")
        registro = Registro(
            localizacao=Point(longitude, latitude, srid=4326),
            status=StatusModeracao.PENDENTE,
            **dados,
        )
        try:
            registro.full_clean()
        except DjangoValidationError as erro:
            raise DRFValidationError(erros_para_drf(erro)) from erro
        registro.save()
        return registro


# --------------------------------------------------------------------------- #
# Moderação
# --------------------------------------------------------------------------- #
class RegistroModeracaoSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(read_only=True)
    longitude = serializers.FloatField(read_only=True)
    fotos = FotoModeracaoSerializer(many=True, read_only=True)
    municipio = serializers.SerializerMethodField()

    class Meta:
        model = Registro
        fields = [
            "id",
            "categoria",
            "latitude",
            "longitude",
            "ponto_referencia",
            "descricao",
            "area_estimada_m2",
            "em_uso",
            "nome_parque",
            "status_funcionamento",
            "capacidade_publico",
            "estrutura",
            "status",
            "motivo_rejeicao",
            "duplicata_de",
            "moderado_por",
            "moderado_em",
            "criado_em",
            "atualizado_em",
            "municipio",
            "fotos",
        ]

    def get_municipio(self, obj):
        codigo = getattr(obj, "municipio_codigo", None)
        if not codigo:
            return None
        return {
            "codigo_ibge": codigo,
            "nome": getattr(obj, "municipio_nome", None),
            "uf": getattr(obj, "municipio_uf", None),
        }


class RegistroEdicaoSerializer(serializers.ModelSerializer):
    """PATCH do moderador: corrige o conteúdo, nunca os campos de moderação."""

    latitude = serializers.FloatField(required=False, write_only=True)
    longitude = serializers.FloatField(required=False, write_only=True)

    class Meta:
        model = Registro
        fields = [
            "categoria",
            "latitude",
            "longitude",
            "ponto_referencia",
            "descricao",
            "area_estimada_m2",
            "em_uso",
            "nome_parque",
            "status_funcionamento",
            "capacidade_publico",
            "estrutura",
        ]

    def update(self, instancia, dados):
        latitude = dados.pop("latitude", None)
        longitude = dados.pop("longitude", None)
        for campo, valor in dados.items():
            setattr(instancia, campo, valor)
        if latitude is not None or longitude is not None:
            lat = latitude if latitude is not None else instancia.latitude
            lng = longitude if longitude is not None else instancia.longitude
            instancia.localizacao = Point(lng, lat, srid=4326)
        try:
            instancia.full_clean()
        except DjangoValidationError as erro:
            raise DRFValidationError(erros_para_drf(erro)) from erro
        instancia.save()
        return instancia


class HistoricoSerializer(serializers.ModelSerializer):
    moderador = serializers.SerializerMethodField()

    class Meta:
        model = HistoricoModeracao
        fields = ["id", "status_anterior", "status_novo", "moderador", "observacao", "criado_em"]

    def get_moderador(self, obj):
        return obj.moderador.get_username() if obj.moderador else None


class FotoLegendaSerializer(serializers.ModelSerializer):
    class Meta:
        model = FotoRegistro
        fields = ["id", "legenda"]
        read_only_fields = ["id"]
