"""Modelos geoespaciais do GeoCorrente.

Cemitérios e parques de vaquejada ficam em uma única tabela, diferenciados por
``categoria``. Assim o mapa, a moderação e os relatórios usam uma só consulta, e
as restrições do banco impedem a mistura de campos entre as categorias.
"""
import uuid

from django.conf import settings
from django.contrib.gis.db import models
from django.contrib.gis.measure import D
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import transaction
from django.db.models import F, OuterRef, Q, Subquery
from django.utils import timezone

TAMANHO_MAXIMO_FOTO_BYTES = 5 * 1024 * 1024


def validar_area_de_abrangencia(ponto):
    if not Municipio.objects.filter(limite__covers=ponto).exists():
        raise ValidationError(
            "A coordenada está fora de Corrente (PI) e dos municípios vizinhos.",
            code="fora_da_area",
        )


def validar_tamanho_foto(arquivo):
    if arquivo.size > TAMANHO_MAXIMO_FOTO_BYTES:
        raise ValidationError("A foto deve ter no máximo 5 MB.", code="foto_grande")


def caminho_foto(instancia, nome_arquivo):
    # O nome enviado é descartado para não expor dados nem permitir adivinhar URLs.
    extensao = nome_arquivo.rsplit(".", 1)[-1].lower()
    return f"registros/{instancia.registro_id}/{uuid.uuid4().hex}.{extensao}"


class Categoria(models.TextChoices):
    CEMITERIO = "CEMITERIO", "Cemitério"
    PARQUE_VAQUEJADA = "PARQUE_VAQUEJADA", "Parque de vaquejada"


class StatusModeracao(models.TextChoices):
    PENDENTE = "PENDENTE", "Pendente"
    APROVADO = "APROVADO", "Aprovado"
    REJEITADO = "REJEITADO", "Rejeitado"


class StatusFuncionamento(models.TextChoices):
    ATIVO = "ATIVO", "Ativo"
    INATIVO = "INATIVO", "Inativo"


class Municipio(models.Model):
    """Corrente e municípios vizinhos, com os limites oficiais do IBGE."""

    codigo_ibge = models.CharField("código IBGE", max_length=7, primary_key=True)
    nome = models.CharField(max_length=120)
    uf = models.CharField("UF", max_length=2)
    limite = models.MultiPolygonField(srid=4326, geography=True)

    class Meta:
        verbose_name = "município"
        verbose_name_plural = "municípios"
        ordering = ["nome"]

    def __str__(self):
        return f"{self.nome}/{self.uf}"


class RegistroQuerySet(models.QuerySet):
    def publicos(self):
        return self.filter(status=StatusModeracao.APROVADO)

    def pendentes(self):
        return self.filter(status=StatusModeracao.PENDENTE)

    def com_municipio(self):
        """Anota o município de cada ponto, calculado a partir dos limites do IBGE.

        Um ponto exatamente na divisa conta para um só município, para que a soma
        dos totais por município coincida com o total geral do relatório.
        """
        municipio = Municipio.objects.filter(limite__covers=OuterRef("localizacao")).order_by(
            "codigo_ibge"
        )
        return self.annotate(
            municipio_codigo=Subquery(municipio.values("codigo_ibge")[:1]),
            municipio_nome=Subquery(municipio.values("nome")[:1]),
            municipio_uf=Subquery(municipio.values("uf")[:1]),
        )

    def no_municipio(self, codigo_ibge):
        return self.com_municipio().filter(municipio_codigo=codigo_ibge)

    def proximos_de(self, ponto, raio_metros=100):
        return self.filter(localizacao__dwithin=(ponto, D(m=raio_metros)))


class Registro(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Campos comuns
    categoria = models.CharField(max_length=20, choices=Categoria.choices)
    localizacao = models.PointField(
        "localização",
        srid=4326,
        geography=True,
        validators=[validar_area_de_abrangencia],
        help_text="Ponto WGS 84 (longitude, latitude).",
    )
    ponto_referencia = models.CharField("ponto de referência", max_length=255)
    descricao = models.TextField(
        "descrição e observações ambientais",
        help_text="Ex.: proximidade de corpos d'água, ruído, gestão de resíduos.",
    )

    # Campos específicos de cemitério
    area_estimada_m2 = models.PositiveIntegerField(
        "área estimada (m²)", null=True, blank=True, validators=[MinValueValidator(1)]
    )
    em_uso = models.BooleanField(
        "ainda em uso", null=True, blank=True, help_text="Vazio significa não informado."
    )

    # Campos específicos de parque de vaquejada
    nome_parque = models.CharField("nome do parque", max_length=160, blank=True)
    status_funcionamento = models.CharField(
        "status de funcionamento",
        max_length=10,
        choices=StatusFuncionamento.choices,
        blank=True,
    )
    capacidade_publico = models.PositiveIntegerField(
        "capacidade estimada de público",
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )
    estrutura = models.TextField("estrutura disponível", blank=True)

    # Moderação
    status = models.CharField(
        "status de moderação",
        max_length=10,
        choices=StatusModeracao.choices,
        default=StatusModeracao.PENDENTE,
    )
    motivo_rejeicao = models.TextField("motivo da rejeição", blank=True)
    duplicata_de = models.ForeignKey(
        "self",
        verbose_name="duplicata de",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="duplicatas",
    )
    moderado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="moderado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="registros_moderados",
    )
    moderado_em = models.DateTimeField("moderado em", null=True, blank=True)

    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    objects = RegistroQuerySet.as_manager()

    class Meta:
        verbose_name = "registro"
        verbose_name_plural = "registros"
        ordering = ["-criado_em"]
        indexes = [
            models.Index(fields=["status", "categoria"], name="registro_status_categoria"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(categoria__in=Categoria.values),
                name="registro_categoria_valida",
            ),
            models.CheckConstraint(
                condition=Q(status__in=StatusModeracao.values),
                name="registro_status_valido",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        categoria=Categoria.CEMITERIO,
                        nome_parque="",
                        status_funcionamento="",
                        capacidade_publico__isnull=True,
                        estrutura="",
                    )
                    | Q(
                        categoria=Categoria.PARQUE_VAQUEJADA,
                        area_estimada_m2__isnull=True,
                        em_uso__isnull=True,
                    )
                ),
                name="registro_campos_da_categoria",
                violation_error_message="Há campos incompatíveis com a categoria.",
            ),
            models.CheckConstraint(
                condition=~Q(status=StatusModeracao.REJEITADO) | ~Q(motivo_rejeicao=""),
                name="registro_rejeicao_com_motivo",
                violation_error_message="Informe o motivo da rejeição.",
            ),
            models.CheckConstraint(
                condition=Q(duplicata_de__isnull=True) | ~Q(duplicata_de=F("id")),
                name="registro_nao_duplica_a_si",
                violation_error_message="Um registro não pode ser duplicata de si mesmo.",
            ),
        ]

    def __str__(self):
        rotulo = self.nome_parque or self.ponto_referencia
        return f"{self.get_categoria_display()}: {rotulo}"

    @property
    def latitude(self):
        return self.localizacao.y

    @property
    def longitude(self):
        return self.localizacao.x

    def clean(self):
        super().clean()
        if self.categoria == Categoria.CEMITERIO:
            proibidos = ("nome_parque", "status_funcionamento", "capacidade_publico", "estrutura")
        elif self.categoria == Categoria.PARQUE_VAQUEJADA:
            proibidos = ("area_estimada_m2", "em_uso")
        else:
            return

        erros = {
            campo: "Este campo não se aplica à categoria selecionada."
            for campo in proibidos
            if getattr(self, campo) not in (None, "")
        }
        if erros:
            raise ValidationError(erros)

    def possiveis_duplicatas(self, raio_metros=100):
        """Registros da mesma categoria próximos, exceto os já rejeitados."""
        return (
            Registro.objects.proximos_de(self.localizacao, raio_metros)
            .filter(categoria=self.categoria)
            .exclude(pk=self.pk)
            .exclude(status=StatusModeracao.REJEITADO)
        )

    def aprovar(self, moderador, observacao=""):
        self.motivo_rejeicao = ""
        self.duplicata_de = None
        self._alterar_status(StatusModeracao.APROVADO, moderador, observacao)

    def rejeitar(self, moderador, motivo, duplicata_de=None):
        motivo = (motivo or "").strip()
        if not motivo:
            raise ValidationError({"motivo_rejeicao": "Informe o motivo da rejeição."})
        if duplicata_de is not None and duplicata_de.pk == self.pk:
            raise ValidationError(
                {"duplicata_de": "Um registro não pode ser duplicata de si mesmo."}
            )
        self.motivo_rejeicao = motivo
        self.duplicata_de = duplicata_de
        self._alterar_status(StatusModeracao.REJEITADO, moderador, motivo)

    def reabrir(self, moderador, observacao=""):
        """Devolve o registro à fila, retirando-o do mapa público se estava aprovado."""
        self.motivo_rejeicao = ""
        self.duplicata_de = None
        self._alterar_status(StatusModeracao.PENDENTE, moderador, observacao)

    @transaction.atomic
    def _alterar_status(self, novo_status, moderador, observacao):
        status_anterior = self.status
        self.status = novo_status
        self.moderado_por = moderador
        self.moderado_em = timezone.now()
        self.save(
            update_fields=[
                "status",
                "motivo_rejeicao",
                "duplicata_de",
                "moderado_por",
                "moderado_em",
                "atualizado_em",
            ]
        )
        HistoricoModeracao.objects.create(
            registro=self,
            status_anterior=status_anterior,
            status_novo=novo_status,
            moderador=moderador,
            observacao=observacao,
        )


class FotoRegistro(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    registro = models.ForeignKey(Registro, on_delete=models.CASCADE, related_name="fotos")
    imagem = models.ImageField(
        upload_to=caminho_foto,
        validators=[
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
            validar_tamanho_foto,
        ],
    )
    legenda = models.CharField(max_length=160, blank=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "foto do registro"
        verbose_name_plural = "fotos dos registros"
        ordering = ["criado_em"]

    def __str__(self):
        return f"Foto de {self.registro_id}"


class HistoricoModeracao(models.Model):
    registro = models.ForeignKey(Registro, on_delete=models.CASCADE, related_name="historico")
    status_anterior = models.CharField(max_length=10, choices=StatusModeracao.choices)
    status_novo = models.CharField(max_length=10, choices=StatusModeracao.choices)
    moderador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="acoes_moderacao",
    )
    observacao = models.TextField("observação", blank=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "histórico de moderação"
        verbose_name_plural = "históricos de moderação"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.registro_id}: {self.status_anterior} -> {self.status_novo}"
