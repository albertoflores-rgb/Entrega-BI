# -*- coding: utf-8 -*-
"""Corre query_item_total_template.sql para UN equipo de E-Catman
(filtro de categorias parametrizado via teams_config.py) y guarda el
CSV resultado.

Uso:
    python run_query_team.py <team_key>
    python run_query_team.py perecederos
    python run_query_team.py --list           # ver equipos disponibles

Mismo query base que usa Abarrotes (query_item_total_abarrotes.sql,
v4.2 -- 4 momentos YTD/MTD/L7D/AMX) pero con el filtro de categorias
como parametro @cat_filter en vez de hardcoded -- UN query, N equipos.
Ver README.md de esta carpeta para el detalle de la decision.
"""
import sys
from pathlib import Path

from google.cloud import bigquery

from teams_config import TEAMS

PROJECT = "wmt-intl-cons-mx-users"
SCRIPT_DIR = Path(__file__).parent
SQL_PATH = SCRIPT_DIR / "query_item_total_template.sql"


def run(team_key: str) -> None:
    if team_key not in TEAMS:
        sys.exit(f"Equipo desconocido: '{team_key}'. Opciones: {', '.join(TEAMS)}")
    team = TEAMS[team_key]
    out_csv = SCRIPT_DIR / f"raw_bq_item_total_{team_key}.csv"

    sql = SQL_PATH.read_text(encoding="utf-8")

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ArrayQueryParameter("cat_filter", "INT64", team["cat_nbrs"]),
        ]
    )
    client = bigquery.Client(project=PROJECT)
    print(f"Ejecutando query para '{team_key}' ({team['area']}, owner: {team['owner']}) contra {PROJECT} ...")
    print("Categorias:", team["cat_nbrs"])
    job = client.query(sql, job_config=job_config, project=PROJECT)
    df = job.to_dataframe()

    print("Filas:", len(df))
    print("Categorias distintas encontradas:", sorted(df["Cat_Nbr"].unique().tolist()))
    df.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print("Guardado en", out_csv)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit("Uso: python run_query_team.py <team_key>\nEquipos disponibles: " + ", ".join(TEAMS))
    if sys.argv[1] == "--list":
        for key, cfg in TEAMS.items():
            print(f"{key:18s} {cfg['owner']:12s} {cfg['area']}")
        sys.exit(0)
    run(sys.argv[1])
