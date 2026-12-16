# -*- coding: utf-8 -*-
"""Corre query_diario_raw_template.sql UNA SOLA VEZ para las 76
categorias del NEGOCIO COMPLETO (6 equipos E-Catman + Abarrotes + 5
categorias 'huerfanas' -- mismo universo que el tablero "Total
Departamentos", ver teams_config.all_cat_nbrs_universe()) y guarda el
resultado en un solo Parquet.

**Migrado a grano DIARIO 07-sep-2026** (antes colapsaba a Mes DENTRO
del query de BigQuery) -- pedido explicito de Alberto para poder
calcular metricas LY de margen/utilidad con la fecha exacta de cada
venta, no solo el mes calendario, y dejar la puerta abierta a vistas
por dia sin tener que volver a pagar un query a BigQuery. El costo de
BQ es IDENTICO al de la version mensual (ver nota completa en
query_diario_raw_template.sql) -- lo que cambia es el numero de FILAS
del resultado (~10-20x mas, dias con venta en vez de meses con venta),
por lo que el .parquet resultante y el RAM usado durante el pull son
mas grandes, aunque siguen siendo ordenes de magnitud mas chicos que
el intento fallido con Club a nivel Tienda-Item (ver README).

Grano: Fecha x Item (SIN Club -- misma razon que la version mensual,
ver query_diario_raw_template.sql).

Por que UNA sola pasada para las 76 categorias (no varios pulls
separados): el filtro de categoria se aplica DESPUES del escaneo
completo de las tablas base (SKU_DLY_POS, Sams_Ventas) -- el costo lo
domina el rango de fechas escaneado, no cuantas categorias trae el
filtro. Ver teams_config.py / run_query_combined.py para el mismo
insight ya aplicado al pipeline de los tableros estaticos.

Costo de BQ (bytes escaneados/facturados) estimado: ~15-16 GB (escala
con los DIAS escaneados -- 2025-01-01 -> hoy -- no con las categorias
ni con el grano de salida) + un query chico adicional contra
MDSE_INVENTORY para costo/precio (no escala con fechas, es snapshot).
No es gratis -- no lo corras por rutina automatica sin pensarlo.
Requiere el paquete `google-cloud-bigquery-storage` instalado (ya en
requirements.txt) -- sin el, `to_dataframe()` cae a REST y puede
tardar 5-10x mas.

Uso:
    python pull_data.py
"""
from __future__ import annotations
import sys
from datetime import date, timedelta
from pathlib import Path

from google.cloud import bigquery

APP_DIR = Path(__file__).parent
CATMAN_DIR = APP_DIR.parent
sys.path.insert(0, str(CATMAN_DIR))

from teams_config import all_cat_nbrs_universe  # noqa: E402

PROJECT = "wmt-intl-cons-mx-users"
SQL_PATH = APP_DIR / "query_diario_raw_template.sql"
OUT_PARQUET = APP_DIR / "historico_diario_combined.parquet"

DATE_INI = "2025-01-01"
DATE_FIN = (date.today() - timedelta(days=1)).isoformat()  # ayer -- hoy suele venir incompleto


def run(out_parquet: Path | None = None, skip_if_exists: bool = True) -> Path:
    """Descarga la base diaria completa. `out_parquet` permite escribir
    a una ruta distinta (usado por refresh_and_package.py para hacer un
    refresh atomico sin pisar el parquet en vivo hasta que todo el
    pipeline -- base + margen + merge -- termine bien)."""
    out_parquet = out_parquet or OUT_PARQUET
    if skip_if_exists and out_parquet.exists():
        print(f"{out_parquet.name} ya existe -- se salta la descarga.")
        print("Borralo si quieres forzar un refresh: borra el archivo y vuelve a correr este script.")
        return out_parquet

    cats = all_cat_nbrs_universe()
    template = SQL_PATH.read_text(encoding="utf-8")
    sql = template.replace("{DATE_INI}", DATE_INI).replace("{DATE_FIN}", DATE_FIN)

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ArrayQueryParameter("cat_filter", "INT64", cats),
        ]
    )
    client = bigquery.Client(project=PROJECT)
    print(f"Ejecutando UNA sola pasada DIARIA para {len(cats)} categorias (NEGOCIO COMPLETO: 6 equipos + Abarrotes + huerfanas)...")
    print(f"Rango: {DATE_INI} -> {DATE_FIN}")
    job = client.query(sql, job_config=job_config, project=PROJECT)
    df = job.to_dataframe()
    bytes_billed = getattr(job, "total_bytes_billed", None)
    if bytes_billed is not None:
        print(f"Bytes facturados por BigQuery: {bytes_billed / (1024**3):.2f} GB")

    print("Filas totales:", len(df))
    print("Items distintos:", df["ITEM_NBR"].nunique())
    print("Categorias distintas:", df["CAT_NBR"].nunique())
    print("Dias distintos:", df["Fecha"].nunique())
    df.to_parquet(out_parquet, index=False)
    print("Guardado en", out_parquet)
    return out_parquet


if __name__ == "__main__":
    run()
