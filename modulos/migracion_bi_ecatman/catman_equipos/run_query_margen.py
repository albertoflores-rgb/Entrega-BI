"""Corre el query de margen de historico_app_v2 para todo E-Catman.

El query es deliberadamente el mismo template de historico_app_v2; solo se
resuelven fechas y el filtro de categorias. Una corrida alimenta los ocho
Insights y evita pagar BigQuery por tablero.
"""
from datetime import date, timedelta
from pathlib import Path
import sys
from google.cloud import bigquery

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from teams_config import all_cat_nbrs_universe

SQL_PATH = ROOT / "query_margen_inicial_sostenido_diario_template.sql"
OUT = ROOT / "raw_margen_inicial_sostenido_diario.csv"
PROJECT = "wmt-intl-cons-mx-users"


def run() -> None:
    yesterday = date.today() - timedelta(days=1)
    sql = SQL_PATH.read_text(encoding="utf-8").replace("{DATE_INI}", f"{yesterday.year}-01-01")
    sql = sql.replace("{DATE_FIN}", yesterday.isoformat())
    config = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ArrayQueryParameter("cat_filter", "INT64", all_cat_nbrs_universe()),
    ])
    client = bigquery.Client(project=PROJECT)
    print(f"Ejecutando margen historico_app_v2: 01-01-{yesterday.year} a {yesterday}...")
    job = client.query(sql, job_config=config, project=PROJECT)
    frame = job.to_dataframe()
    print(f"Filas: {len(frame):,}; bytes billed: {(job.total_bytes_billed or 0) / 1e9:.3f} GB")
    frame.to_csv(OUT, index=False, encoding="utf-8-sig")
    print("Guardado:", OUT)


if __name__ == "__main__":
    run()
