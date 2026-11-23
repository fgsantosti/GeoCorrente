from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Categoria, Municipio, Registro, StatusFuncionamento, StatusModeracao

CENTRO = Point(-45.162, -10.441, srid=4326)
CODIGO_CORRENTE = "2202901"
CODIGO_RIACHO_FRIO = "2208858"


def novo_cemiterio(**campos):
    dados = {
        "categoria": Categoria.CEMITERIO,
        "localizacao": CENTRO,
        "ponto_referencia": "Próximo à estrada vicinal",
        "descricao": "Área próxima a um riacho.",
    }
    return Registro(**(dados | campos))


def novo_parque(**campos):
    dados = {
        "categoria": Categoria.PARQUE_VAQUEJADA,
        "localizacao": CENTRO,
        "ponto_referencia": "Saída da cidade",
        "descricao": "Ruído em dias de evento.",
    }
    return Registro(**(dados | campos))


class RegistroTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.moderador = get_user_model().objects.create_user("moderador", password="teste")

    def test_novo_registro_fica_pendente_e_fora_do_mapa(self):
        registro = novo_cemiterio(area_estimada_m2=300, em_uso=True)
        registro.full_clean()
        registro.save()

        self.assertEqual(registro.status, StatusModeracao.PENDENTE)
        self.assertFalse(Registro.objects.publicos().exists())

    def test_parque_valido_passa_na_validacao(self):
        novo_parque(
            nome_parque="Parque Teste",
            status_funcionamento=StatusFuncionamento.ATIVO,
            capacidade_publico=500,
        ).full_clean()

    def test_coordenada_fora_da_area_e_recusada(self):
        registro = novo_cemiterio(localizacao=Point(-42.8, -5.09, srid=4326))
        with self.assertRaises(ValidationError) as contexto:
            registro.full_clean()
        self.assertIn("localizacao", contexto.exception.message_dict)

    def test_limites_de_corrente_e_dos_seis_vizinhos_estao_carregados(self):
        self.assertEqual(Municipio.objects.count(), 7)
        self.assertEqual(Municipio.objects.filter(uf="BA").count(), 1)

    def test_ponto_em_municipio_vizinho_e_aceito(self):
        ponto = Municipio.objects.get(pk=CODIGO_RIACHO_FRIO).limite.point_on_surface
        novo_cemiterio(localizacao=ponto).full_clean()

    def test_relatorio_pode_filtrar_por_municipio(self):
        em_corrente = novo_cemiterio()
        em_corrente.save()
        ponto_vizinho = Municipio.objects.get(pk=CODIGO_RIACHO_FRIO).limite.point_on_surface
        no_vizinho = novo_parque(localizacao=ponto_vizinho)
        no_vizinho.save()

        self.assertEqual(list(Registro.objects.no_municipio(CODIGO_CORRENTE)), [em_corrente])
        self.assertEqual(list(Registro.objects.no_municipio(CODIGO_RIACHO_FRIO)), [no_vizinho])

        anotado = Registro.objects.com_municipio().get(pk=no_vizinho.pk)
        self.assertEqual((anotado.municipio_nome, anotado.municipio_uf), ("Riacho Frio", "PI"))

    def test_clean_aponta_campo_de_outra_categoria(self):
        with self.assertRaises(ValidationError) as contexto:
            novo_cemiterio(nome_parque="Indevido").full_clean()
        self.assertIn("nome_parque", contexto.exception.message_dict)

    def test_banco_recusa_campo_de_outra_categoria(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            novo_parque(area_estimada_m2=100).save()

    def test_banco_recusa_rejeicao_sem_motivo(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            novo_cemiterio(status=StatusModeracao.REJEITADO).save()

    def test_banco_recusa_registro_duplicata_de_si(self):
        registro = novo_cemiterio()
        registro.save()
        registro.duplicata_de = registro
        with self.assertRaises(IntegrityError), transaction.atomic():
            registro.save()

    def test_ciclo_de_moderacao_gera_historico(self):
        registro = novo_cemiterio()
        registro.save()

        registro.aprovar(self.moderador)
        self.assertTrue(Registro.objects.publicos().filter(pk=registro.pk).exists())

        registro.rejeitar(self.moderador, "Informação falsa")
        self.assertFalse(Registro.objects.publicos().exists())

        registro.reabrir(self.moderador)
        registro.refresh_from_db()
        self.assertEqual(registro.status, StatusModeracao.PENDENTE)
        self.assertEqual(registro.motivo_rejeicao, "")
        self.assertEqual(registro.historico.count(), 3)

    def test_rejeitar_exige_motivo(self):
        registro = novo_cemiterio()
        registro.save()
        with self.assertRaises(ValidationError):
            registro.rejeitar(self.moderador, "   ")

    def test_duplicatas_consideram_distancia_e_categoria(self):
        original = novo_cemiterio()
        original.save()
        perto = novo_cemiterio(localizacao=Point(-45.1621, -10.441, srid=4326))
        perto.save()
        longe = novo_cemiterio(localizacao=Point(-45.18, -10.441, srid=4326))
        longe.save()
        outra_categoria = novo_parque()
        outra_categoria.save()

        self.assertEqual(list(original.possiveis_duplicatas()), [perto])
