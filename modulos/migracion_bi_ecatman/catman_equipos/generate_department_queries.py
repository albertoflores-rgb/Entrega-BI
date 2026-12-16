# -*- coding: utf-8 -*-
"""Genera un .sql literal (categorias ya escritas, sin @cat_filter) por
cada equipo de E-Catman y lo guarda en su carpeta del repo de GitHub
(Tableros-E-Catman-s/<carpeta del depto>/), listo para pegar directo en
la consola de BigQuery sin depender de Python ni de query parameters.

Por que un generador y no editar 6 archivos a mano:
  teams_config.py sigue siendo la UNICA fuente de verdad de categorias.
  Si una categoria cambia, se edita ahi UNA vez y se vuelve a correr
  este script -- nunca se editan los .sql generados a mano (si alguien
  lo hace, el siguiente `python generate_department_queries.py` lo
  pisa con la version correcta de teams_config.py).

Uso:
    python generate_department_queries.py
"""
import re
from pathlib import Path

from teams_config import TEAMS

SCRIPT_DIR = Path(__file__).parent
TEMPLATE_PATH = SCRIPT_DIR / "query_item_total_template.sql"
GITHUB_REPO_ROOT = SCRIPT_DIR.parent / "Tableros-E-Catman-s"

HEADER_TEMPLATE = """-- ============================================================
-- query_item_total_{team_key}.sql
-- Departamento : {area}
-- Owner        : {owner}
-- Generado     : {date} -- via catman_equipos/generate_department_queries.py
--
-- NO EDITAR ESTE ARCHIVO A MANO. Se genera automaticamente desde
-- catman_equipos/query_item_total_template.sql + catman_equipos/teams_config.py
-- (fuente de verdad de las categorias). Si necesitas ajustar categorias,
-- edita teams_config.py en el workspace principal y vuelve a correr
-- generate_department_queries.py -- este archivo se pisa con la version
-- correcta cada vez.
--
-- Este es un query LITERAL (categorias ya escritas abajo, sin
-- parametros) para que se pueda copiar y pegar directo en la consola
-- de BigQuery. Es funcionalmente identico al query parametrizado que
-- usa la automatizacion (catman_equipos/query_item_total_template.sql
-- con @cat_filter = {cat_nbrs}).
-- ============================================================

"""


def generate_one(team_key: str, cfg: dict, template_sql: str) -> str:
    cats_literal = ", ".join(str(c) for c in cfg["cat_nbrs"])
    header = HEADER_TEMPLATE.format(
        team_key=team_key,
        area=cfg["area"],
        owner=cfg["owner"],
        date="01-sep-2026",
        cat_nbrs=cfg["cat_nbrs"],
    )
    # Reemplaza el bloque de comentario+DECLARE original del template por
    # el header especifico del depto, y el parametro por el literal.
    body = template_sql.split("DECLARE fecha_ayer", 1)[1]
    body = "DECLARE fecha_ayer" + body
    body = body.replace("IN UNNEST(@cat_filter)", f"IN ({cats_literal})")
    replacement_comment = (
        f"-- Filtro de categorias: {cfg['area']} ({cfg['owner']}) -- version LITERAL,\n"
        "-- generada desde teams_config.py. Para ajustar: edita teams_config.py\n"
        "-- y vuelve a correr generate_department_queries.py (no editar aqui)."
    )
    body = re.sub(
        r"--.*Filtro de categorias: PARAMETRO, no hardcoded.*\n--.*Ver teams_config\.py.*\n",
        replacement_comment + "\n",
        body,
    )
    return header + body


def run() -> None:
    template_sql = TEMPLATE_PATH.read_text(encoding="utf-8")

    for team_key, cfg in TEAMS.items():
        dept_dir = GITHUB_REPO_ROOT / cfg["github_folder"]
        dept_dir.mkdir(parents=True, exist_ok=True)

        out_sql = generate_one(team_key, cfg, template_sql)
        out_path = dept_dir / f"query_item_total_{team_key}.sql"
        out_path.write_text(out_sql, encoding="utf-8")
        print(f"{team_key:18s} -> {out_path}")


if __name__ == "__main__":
    run()
