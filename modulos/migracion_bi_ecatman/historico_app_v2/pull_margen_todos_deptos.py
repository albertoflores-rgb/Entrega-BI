"""Corre query_margen_inicial_sostenido_diario_template.sql para el
UNIVERSO COMPLETO (77 categorias, no solo las 6 de Abarrotes) --
fix pedido explicito por Alberto 10-sep-2026: mini_app v2 no traia
margen/costo/precio/utilidad para los departamentos que no son
Abarrotes.

Dry-run confirmado ANTES de correr esto (bigquery-explorer,
10-sep-2026): el costo es FIJO (~39 GB) sin importar si se filtra por
6 o 77 categorias, NI el rango de fechas -- el filtro de categoria se
aplica DESPUES del escaneo completo de WEEKLY_STORE_SHIPS/
SKU_TY_DLY_MUMD. OJO para la rutina semanal (refresh_and_package.py):
a diferencia de pull_data.py, este query SIEMPRE cuesta ~39 GB cada
vez que corre (no hay forma de pedir "solo lo nuevo"), confirmado y
aceptado explicitamente por Alberto 10-sep-2026 como parte del costo
recurrente de mantener la mini_app actualizada cada viernes.
"""
from __future__ import annotations
import sys
from datetime import date, timedelta
from pathlib import Path

from google.cloud import bigquery

APP_DIR = Path(__file__).parent
sys.path.insert(0, str(APP_DIR))
from teams_config import all_cat_nbrs_universe  # noqa: E402

PROJECT = "wmt-intl-cons-mx-users"
SQL_PATH = APP_DIR / "query_margen_inicial_sostenido_diario_template.sql"

DATE_INI = "2025-01-01"
DATE_FIN = (date.today() - timedelta(days=1)).isoformat()

ARCHIVE_DIR = Path(r"C:\Users\a0f07dn\Documents\puppy_workspace\bigquery_results")


def run(out_csv: Path | None = None, archive: bool = True) -> Path:
    """Descarga el margen fresco. `out_csv` permite escribir a una ruta
    temporal (usado por refresh_and_package.py). Si `archive` es True,
    ademas guarda una copia con fecha en bigquery_results/ para
    trazabilidad historica (igual que las corridas manuales)."""
    cats = all_cat_nbrs_universe()
    template = SQL_PATH.read_text(encoding="utf-8")
    sql = template.replace("{DATE_INI}", DATE_INI).replace("{DATE_FIN}", DATE_FIN)

    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ArrayQueryParameter("cat_filter", "INT64", cats)],
    )
    client = bigquery.Client(project=PROJECT)
    print(f"Ejecutando query de margen para {len(cats)} categorias (TODO EL NEGOCIO)...")
    print(f"Rango: {DATE_INI} -> {DATE_FIN}")
    job = client.query(sql, job_config=job_config, project=PROJECT)
    df = job.to_dataframe()

    bytes_billed = getattr(job, "total_bytes_billed", None)
    if bytes_billed is not None:
        print(f"Bytes facturados por BigQuery: {bytes_billed / (1024**3):.2f} GB (0.00 GB = sirvio del cache)")

    print("Filas:", len(df))
    print("Items distintos:", df["ITEM_NBR"].nunique())
    print("Categorias distintas:", df["CAT_NBR"].nunique())

    out_csv = out_csv or (APP_DIR / "_tmp_margen_todos.csv")
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print(f"Guardado en {out_csv}")
    print(f"Tamano: {out_csv.stat().st_size / (1024**2):.1f} MB")

    if archive:
        ARCHIVE_DIR.mkdir(exist_ok=True)
        archive_path = ARCHIVE_DIR / f"margen_inicial_sostenido_diario_{DATE_INI.replace('-', '')}_{DATE_FIN.replace('-', '')}_todos.csv"
        if archive_path != out_csv:
            import shutil
            shutil.copy2(out_csv, archive_path)
            print(f"Copia archivada en {archive_path}")

    return out_csv


if __name__ == "__main__":
    run(out_csv=APP_DIR / "_tmp_margen_todos.csv")
