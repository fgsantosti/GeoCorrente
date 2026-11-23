import json
from pathlib import Path

from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from django.db import migrations

ARQUIVO = Path(__file__).resolve().parent.parent / "dados" / "municipios_corrente_vizinhos.geojson"


def carregar(apps, schema_editor):
    Municipio = apps.get_model("mapeamento", "Municipio")
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))

    for feature in dados["features"]:
        propriedades = feature["properties"]
        geometria = GEOSGeometry(json.dumps(feature["geometry"]), srid=4326)
        if geometria.geom_type == "Polygon":
            geometria = MultiPolygon(geometria, srid=4326)

        Municipio.objects.update_or_create(
            codigo_ibge=propriedades["codigo_ibge"],
            defaults={
                "nome": propriedades["nome"],
                "uf": propriedades["uf"],
                "limite": geometria,
            },
        )


def remover(apps, schema_editor):
    apps.get_model("mapeamento", "Municipio").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("mapeamento", "0002_municipios_e_fotos")]

    operations = [migrations.RunPython(carregar, remover)]
