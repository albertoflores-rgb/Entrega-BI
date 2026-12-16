# -*- coding: utf-8 -*-
"""Capa de datos de la mini-app -- variante MENSUAL multi-equipo (la
UI sigue mostrando/agregando por mes, pero la fuente subyacente ahora
es DIARIA -- ver abajo).

Fuente de datos UNICA (migrada a grano DIARIO 07-sep-2026): parquet
pre-pulled (historico_diario_combined.parquet) -- grano Fecha x Item
(SIN club), las 76 categorias del negocio completo. db.py sigue
agregando a Anio/Mes en DuckDB exactamente igual que con la version
mensual anterior -- lo que cambio es que la fuente ya no pierde el dia
exacto, lo que a su vez permite calcular Costo Promedio LY/TY REAL por
periodo (ver get_metrics_table) en vez de un snapshot de HOY aplicado
a todos los meses. Cubre los niveles Categoria / Subcategoria / Item.

El nivel Tienda-Item (query en vivo a BigQuery, 1 item a la vez) se
QUITO por pedido explicito de Alberto 07-sep-2026 -- Item queda como
el nivel mas profundo. Esto simplifica la mini-app: ya no necesita un
cliente de BigQuery en tiempo de ejecucion (google-cloud-bigquery
sigue en requirements.txt SOLO porque pull_data.py lo usa para el
pull inicial/refresh, no db.py/app.py).

teams_config.py sigue siendo la UNICA fuente de verdad de que
categorias le tocan a cada equipo (y de ABARROTES_CAT_NBRS) -- no se
duplica esa lista aqui, solo se combina en el dict local AREAS.
"""
from __future__ import annotations
import sys
from pathlib import Path

import duckdb

APP_DIR = Path(__file__).parent
CATMAN_DIR = APP_DIR.parent

# teams_config.py normalmente vive en la carpeta padre (repo completo,
# junto al resto del pipeline de Pipeline_Compartido_Equipos). Pero
# cuando esta mini-app se comparte SUELTA (zip standalone, sin el
# repo alrededor -- ver INICIAR_MINI_APP.bat / README "Compartir esta
# app"), se incluye una COPIA de teams_config.py directo en esta
# carpeta para que siga siendo portable sin importar donde se
# descomprima. Se prefiere la copia local si existe (evita depender
# de una estructura de carpetas que el destinatario no tiene).
if (APP_DIR / "teams_config.py").exists():
    sys.path.insert(0, str(APP_DIR))
else:
    sys.path.insert(0, str(CATMAN_DIR))

from teams_config import TEAMS, ABARROTES_CAT_NBRS, all_cat_nbrs_universe  # noqa: E402

# "Areas" que puede elegir el usuario en el selector de esta mini-app --
# los 6 equipos de teams_config.TEAMS SIN modificarlos (no se muta ese
# dict -- lo usa tambien el pipeline de produccion de los tableros
# estaticos, run_team_pipeline.py / run_query_combined.py, y no queremos
# ningun efecto secundario ahi) + una entrada local "abarrotes" que
# reusa ABARROTES_CAT_NBRS (unica fuente de verdad ya existente en
# teams_config.py) para no duplicar la lista de categorias, + una
# entrada "todo_el_negocio" (agregada 03-sep-2026) que junta las 76
# categorias completas (6 equipos + Abarrotes + 5 huerfanas, mismo
# universo que "Total Departamentos") para poder ver/filtrar el
# negocio completo sin tener que sumar areas a mano. A proposito NO se
# agrega a teams_config.TEAMS ni a teams_config.EXTRA_TEAMS -- esos dos
# dicts alimentan run_team_pipeline.py/main.py de W5/W6, y Abarrotes ya
# tiene su propio pipeline (W4) separado a proposito; solo esta
# mini-app de historico MENSUAL necesita verlos como areas mas.
AREAS: dict = {
    "todo_el_negocio": {
        "owner": "Alberto",
        "area": "Todo el Negocio (76 categorias)",
        "cat_nbrs": all_cat_nbrs_universe(),
    },
    **TEAMS,
    "abarrotes": {
        "owner": "Abarrotes",
        "area": "Abarrotes",
        "cat_nbrs": ABARROTES_CAT_NBRS,
    },
}

_con: duckdb.DuckDBPyConnection | None = None

LEVEL_COL = {
    "categoria": "CAT_NBR",
    "subcategoria": "SUBCAT_NBR",
    "item": "ITEM_NBR",
}
LEVEL_LABEL_COL = {
    "categoria": "CAT_NOMBRE",
    "subcategoria": "SUBCAT_NOMBRE",
    "item": "ITEM_DESC_1",
}


def get_connection() -> duckdb.DuckDBPyConnection:
    global _con
    if _con is None:
        _con = duckdb.connect(database=":memory:")
        parquet_path = (APP_DIR / "historico_diario_combined.parquet").as_posix()
        _con.execute(f"CREATE VIEW fact AS SELECT * FROM read_parquet('{parquet_path}')")
    return _con


def get_teams() -> list[dict]:
    return [{"key": k, "label": cfg["area"], "owner": cfg["owner"]} for k, cfg in AREAS.items()]


def _team_cat_nbrs(team_key: str) -> list[int]:
    if team_key not in AREAS:
        raise ValueError(f"Equipo desconocido: {team_key}")
    return AREAS[team_key]["cat_nbrs"]


def n_months_2026() -> int:
    con = get_connection()
    r = con.execute("SELECT MAX(Mes) FROM fact WHERE Anio = 2026").fetchone()[0]
    return int(r) if r is not None else 0


def get_entities(team_key: str, level: str, cat_filter: int | None = None,
                  subcat_filter: int | None = None, search: str | None = None,
                  limit: int = 200):
    """Nivel tienda_item NO se resuelve aqui -- ver get_tienda_item_clubs()."""
    con = get_connection()
    team_cats = _team_cat_nbrs(team_key)
    cats_sql = ",".join(str(c) for c in team_cats)  # confiable -- viene de teams_config.py

    key_col = LEVEL_COL[level]
    label_col = LEVEL_LABEL_COL[level]
    where = [f"CAT_NBR IN ({cats_sql})"]
    params: list = []
    if level in ("subcategoria", "item") and cat_filter is not None:
        where.append("CAT_NBR = ?")
        params.append(cat_filter)
    if level == "item" and subcat_filter is not None:
        where.append("SUBCAT_NBR = ?")
        params.append(subcat_filter)
    # Buscador de item: por descripcion O por numero de item (parcial o
    # exacto) -- un solo campo, no dos separados (DRY, evita mantener 2
    # inputs/handlers casi identicos en el frontend). Si el usuario
    # escribe puros digitos, el match EXACTO de ITEM_NBR se ordena
    # primero (pedido explicito: "buscador de item por numero, ademas
    # de por descripcion" -- un numero exacto es intencion clara de
    # encontrar UN item puntual, no una lista para hojear por venta).
    order_by = "total DESC"
    if level == "item" and search:
        where.append("(ITEM_DESC_1 ILIKE ? OR CAST(ITEM_NBR AS VARCHAR) ILIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])
        if search.strip().isdigit():
            order_by = f"CASE WHEN CAST(ITEM_NBR AS VARCHAR) = '{search.strip()}' THEN 0 ELSE 1 END, total DESC"

    extra_meta = ", CAT_NBR" if level in ("subcategoria", "item") else ""
    sql = f"""
        SELECT {key_col} AS key, ANY_VALUE({label_col}) AS label,
               SUM(Venta_Pesos_Fisico + Venta_Pesos_Com) AS total {extra_meta}
        FROM fact
        WHERE {' AND '.join(where)}
        GROUP BY {key_col} {extra_meta}
        ORDER BY {order_by}
        LIMIT {limit}
    """
    rows = con.execute(sql, params).fetchall()
    out = []
    for r in rows:
        e = {"key": str(r[0]), "label": r[1]}
        if extra_meta:
            e["cat_nbr"] = r[3]
        out.append(e)
    return out


def get_worst_items(team_key: str, cat_filter: int | None = None,
                    subcat_filter: int | None = None, limit: int = 20):
    """Items con peor crecimiento YoY, usando venta total TY vs LY.
    Excluye items sin venta LY para no confundir falta de base con caída.
    Reusa el mismo parquet y filtros de la mini-app (sin query BQ)."""
    con = get_connection()
    cats_sql = ",".join(str(c) for c in _team_cat_nbrs(team_key))
    where = [f"CAT_NBR IN ({cats_sql})"]
    params: list = []
    if cat_filter is not None:
        where.append("CAT_NBR = ?")
        params.append(cat_filter)
    if subcat_filter is not None:
        where.append("SUBCAT_NBR = ?")
        params.append(subcat_filter)
    sql = f"""
        SELECT CAST(ITEM_NBR AS VARCHAR) AS key, ANY_VALUE(ITEM_DESC_1) AS label,
               SUM(CASE WHEN Anio = 2025 THEN Venta_Pesos_Fisico + Venta_Pesos_Com ELSE 0 END) AS ly,
               SUM(CASE WHEN Anio = 2026 THEN Venta_Pesos_Fisico + Venta_Pesos_Com ELSE 0 END) AS ty
        FROM fact
        WHERE {' AND '.join(where)} AND Anio IN (2025, 2026)
        GROUP BY ITEM_NBR
        HAVING ly >= 1000
        ORDER BY (ty - ly) / ly ASC
        LIMIT {int(limit)}
    """
    rows = con.execute(sql, params).fetchall()
    return [{"key": r[0], "label": r[1], "ly": r[2], "ty": r[3],
             "growth": (r[3] - r[2]) / r[2] if r[2] else None} for r in rows]


def get_total_series(metric: str, canal: str) -> dict:
    """Serie mensual consolidada de todo el negocio, sin doble conteo."""
    con = get_connection()
    rows = con.execute("""
        SELECT Anio, Mes,
               SUM(Venta_Pzas_Fisico) AS pzas_fisico,
               SUM(Venta_Pesos_Fisico) AS pesos_fisico,
               SUM(Venta_Pzas_Com) AS pzas_com,
               SUM(Venta_Pesos_Com) AS pesos_com
        FROM fact
        WHERE Anio IN (2025, 2026)
        GROUP BY Anio, Mes
    """).fetchall()
    series_rows = [("total_negocio", anio, mes, "Total negocio", *values)
                   for anio, mes, *values in rows]
    return _rows_to_series(series_rows, n_months_2026(), metric, canal)


def get_squad_series(metric: str, canal: str) -> dict:
    """Series mensuales agregadas por squad/area para comparacion.

    El parquet no contiene una columna Squad. La asignacion oficial vive en
    ``AREAS``; las categorias que no pertenecen a un area quedan visibles
    como ``sin_squad`` en vez de desaparecer silenciosamente.
    """
    con = get_connection()
    squad_cats = {
        key: set(cfg["cat_nbrs"])
        for key, cfg in AREAS.items()
        if key != "todo_el_negocio"
    }
    assigned = set().union(*squad_cats.values()) if squad_cats else set()
    universe = set(all_cat_nbrs_universe())
    squad_cats["sin_squad"] = universe - assigned
    labels = {key: AREAS.get(key, {}).get("area", "Sin squad asignado")
              for key in squad_cats}
    labels["sin_squad"] = "Sin squad asignado"

    rows = con.execute("""
        SELECT CAT_NBR, Anio, Mes,
               SUM(Venta_Pzas_Fisico) AS pzas_fisico,
               SUM(Venta_Pesos_Fisico) AS pesos_fisico,
               SUM(Venta_Pzas_Com) AS pzas_com,
               SUM(Venta_Pesos_Com) AS pesos_com
        FROM fact
        WHERE Anio IN (2025, 2026)
        GROUP BY CAT_NBR, Anio, Mes
    """).fetchall()
    cat_to_squad = {
        cat: squad for squad, cats in squad_cats.items() for cat in cats
    }
    grouped = {}
    for cat, anio, mes, pzas_fisico, pesos_fisico, pzas_com, pesos_com in rows:
        squad = cat_to_squad.get(cat)
        if squad is None:
            continue
        key = (squad, anio, mes)
        current = grouped.setdefault(key, [0, 0, 0, 0])
        for idx, value in enumerate((pzas_fisico, pesos_fisico, pzas_com, pesos_com)):
            current[idx] += value or 0

    series_rows = [
        (squad, anio, mes, labels[squad], *values)
        for (squad, anio, mes), values in grouped.items()
    ]
    return _rows_to_series(series_rows, n_months_2026(), metric, canal)


def get_series(team_key: str, level: str, keys: list[str], metric: str, canal: str) -> dict:
    """Series mensuales para Categoria/Subcategoria/Item (parquet local)."""

    con = get_connection()
    team_cats = _team_cat_nbrs(team_key)
    cats_sql = ",".join(str(c) for c in team_cats)
    n_mo = n_months_2026()

    key_col = LEVEL_COL[level]
    label_col = LEVEL_LABEL_COL[level]
    if not keys:
        return {}
    placeholders = ", ".join(["?"] * len(keys))
    group_key_expr = f"CAST({key_col} AS VARCHAR)"
    label_expr = f"ANY_VALUE({label_col})"

    sql = f"""
        SELECT {group_key_expr} AS gkey, Anio, Mes, {label_expr} AS label,
               SUM(Venta_Pzas_Fisico) AS pzas_fisico, SUM(Venta_Pesos_Fisico) AS pesos_fisico,
               SUM(Venta_Pzas_Com) AS pzas_com, SUM(Venta_Pesos_Com) AS pesos_com
        FROM fact
        WHERE CAT_NBR IN ({cats_sql}) AND {key_col} IN ({placeholders}) AND Anio IN (2025, 2026)
        GROUP BY gkey, Anio, Mes
    """
    rows = con.execute(sql, keys).fetchall()
    return _rows_to_series(rows, n_mo, metric, canal)


MONTH_LABELS_ES = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']


def _safe_div(num: float | None, den: float | None) -> float | None:
    """a/b redondeado a 2 decimales, o None si b es 0/None -- evita
    ZeroDivisionError repartido por todo el archivo (DRY)."""
    if not den:
        return None
    return round(num / den, 2) if num is not None else None


def _margen_inicial_sostenido(costo_num: float, retail_num: float, mumd_delta: float) -> tuple[float | None, float | None]:
    """Margen Inicial y Margen Sostenido (08-sep-2026, pedido explicito
    de Alberto, metodologia tomada de 'W2 - Margen pendiente arreglar.sql'
    -- version Sam's de la query de Walmart Autoservicios). ACTUALIZADO
    10-sep-2026 (fix pedido explicito de Alberto: mini_app v2 no traia
    margen/costo/precio/utilidad para los departamentos que no son
    Abarrotes) -- Netships/MUMD ahora se jalaron para las 76 categorias
    reales (todo el negocio), no solo las 6 de Abarrotes. El dry-run
    confirmo que el costo de BigQuery es FIJO (~39 GB, WEEKLY_STORE_SHIPS/
    SKU_TY_DLY_MUMD se escanean completos sin importar el filtro de
    categoria) -- ampliar cobertura no costo mas que la corrida original
    (de hecho sirvio del cache, 0 GB facturados la segunda vez). Ver
    pull_margen_todos_deptos.py / _merge_margen.py.

    Margen Inicial % = (Retail Netships - Costo Netships) / Retail Netships
    -- el margen "de ticket" al momento de RECIBIR la mercancia (Retail =
    piezas recibidas x SELL_PRICE, Costo = piezas recibidas x SHIP_COST).
    OJO: SELL_PRICE aqui sustituye a RETAIL_AMT (que no existe en Sam's) --
    PENDIENTE DE VALIDAR CON NEGOCIO si es equivalente semantico exacto
    (ver cabecera de query_margen_inicial_sostenido_diario_template.sql).

    Margen Sostenido % = el margen que sobrevive despues de descontar el
    efecto neto en $ de TODOS los eventos de markdown/markup del periodo
    (MUMD_Retail_Delta = SUM(retail_pre - retail_cur) de cada evento,
    positivo = el retail neto BAJO por rebajas, negativo = SUBIO por
    alzas). Retail Ajustado = Retail Netships - MUMD_Retail_Delta; si no
    hubo ningun evento ese periodo, MUMD_Retail_Delta=0 y Sostenido =
    Inicial exactamente (comportamiento esperado). NOTA: la separacion
    MD vs MU esta disponible aparte (ver columnas MD_Retail_Delta/
    MU_Retail_Delta en el parquet) pero para esta formula se usa el neto
    total -- evita tener que asumir una convencion de signo por tipo de
    evento que todavia no se ha confirmado con Merch/Finanzas.

    Regresa (margen_inicial_pct, margen_sostenido_pct), (None, None) si
    el periodo no tuvo actividad de Netships (item fuera de Abarrotes, o
    Abarrotes sin embarque ese mes especifico -- Netships es episodico,
    no continuo como las ventas).
    """
    if not retail_num:
        return None, None
    margen_inicial_pct = round((retail_num - costo_num) / retail_num * 100, 1)
    retail_ajustado = retail_num - mumd_delta
    margen_sostenido_pct = round((retail_ajustado - costo_num) / retail_ajustado * 100, 1) if retail_ajustado else None
    return margen_inicial_pct, margen_sostenido_pct


def _pct_change(new: float | None, old: float | None) -> float | None:
    """% de cambio (new vs old) *100, o None si old es 0/None/negativo."""
    if not old:
        return None
    return round((new - old) / old * 100, 2)


def get_metrics_table(team_key: str, level: str, keys: list[str]):
    """Tabla de metricas de negocio a corte MENSUAL, con YTD 2026 y LY
    2025 completo lado a lado para el comparable -- construida 'a
    generales de cada item' (agregando todos los clubs, igual que el
    resto de esta mini-app). Para cada key en `keys` regresa 12 filas
    (Ene..Dic) con, en este orden (pedido explicito de Alberto
    03-sep-2026): Venta $ LY/TY, Venta Piezas LY/TY, CR% YoY, Tendencia
    MoM (encadenada Dic-2025 -> Ene-2026), Utilidad LY/TY, Margen %
    LY/TY, Precio Promedio LY/TY, Costo Promedio LY/TY y Share .com TY.
    Tambien regresa un resumen YTD 2026 y Total 2025.

    Costo/Precio Promedio y Utilidad LY/TY (SUSTITUIDOS 08-sep-2026,
    pedido explicito de Alberto): ya NO se calculan sobre venta fisica
    (`SKU_DLY_POS`, con fallback a snapshot `MDSE_INVENTORY`) -- ahora
    son el costo/retail unitario de Netships (piezas RECIBIDAS, no
    vendidas: Retail = SELL_PRICE al momento de recibir, Costo =
    SHIP_COST), la MISMA fuente ya integrada para Margen Inicial/
    Sostenido (ver `_margen_inicial_sostenido`). Efecto colateral
    esperado: "Margen % LY/TY" ahora es matematicamente identico a
    "Mg. Inicial LY/TY" (misma formula, mismo precio/costo) -- se deja
    asi a proposito (DRY, una sola formula) en vez de mantener 2
    calculos que podrian desalinearse.

    ALCANCE (ACTUALIZADO 10-sep-2026): Netships/MUMD ahora cubre 73 de
    76 categorias del negocio completo (las 3 restantes simplemente no
    tuvieron embarque/evento MUMD en el rango, no es una limitacion de
    cobertura). Sigue siendo episodico -- meses sin embarque real de un
    item especifico muestran s/d en Costo/Precio/Utilidad/Margen %,
    SIN fallback a venta fisica (reemplazo total, no hibrido -- misma
    decision de Alberto sobre consistencia de fuente, ahora aplicada a
    todo el negocio en vez de solo Abarrotes).

    Nota de diseño (DRY): Utilidad = (Margen % / 100) * Venta $ real
    del periodo -- NO Netships_Piezas (que son piezas recibidas, no
    vendidas) -- para que Utilidad se siga leyendo como rentabilidad
    sobre lo que de verdad se vendio, aplicando la tasa de margen
    representativa de Netships/MUMD.
    """
    con = get_connection()
    team_cats = _team_cat_nbrs(team_key)
    cats_sql = ",".join(str(c) for c in team_cats)
    n_mo = n_months_2026()
    if not keys:
        return {}

    key_col = LEVEL_COL[level]
    label_col = LEVEL_LABEL_COL[level]
    placeholders = ", ".join(["?"] * len(keys))

    sales_sql = f"""
        SELECT CAST({key_col} AS VARCHAR) AS gkey, Anio, Mes, ANY_VALUE({label_col}) AS label,
               SUM(Venta_Pzas_Fisico) AS pzas_fisico, SUM(Venta_Pesos_Fisico) AS pesos_fisico,
               SUM(Venta_Pzas_Com) AS pzas_com, SUM(Venta_Pesos_Com) AS pesos_com,
               SUM(Netships_Piezas) AS netships_piezas_num,
               SUM(Netships_Costo_x_Pzas) AS netships_costo_num,
               SUM(Netships_Retail_x_Pzas) AS netships_retail_num,
               SUM(MUMD_Retail_Delta) AS mumd_retail_delta
        FROM fact
        WHERE CAT_NBR IN ({cats_sql}) AND {key_col} IN ({placeholders}) AND Anio IN (2025, 2026)
        GROUP BY gkey, Anio, Mes
    """
    sales_rows = con.execute(sales_sql, keys).fetchall()

    # Reindexa ventas a {gkey: {(anio, mes): {...}}}
    by_key: dict = {}
    for gkey, anio, mes, label, pzas_f, pesos_f, pzas_c, pesos_c, ns_piezas, ns_costo, ns_retail, mumd_delta in sales_rows:
        d = by_key.setdefault(gkey, {"label": label, "cells": {}})
        pzas_tot = float(pzas_f or 0) + float(pzas_c or 0)
        pesos_tot = float(pesos_f or 0) + float(pesos_c or 0)
        d["cells"][(anio, mes)] = {
            "pzas": pzas_tot, "pesos": pesos_tot, "pesos_com": float(pesos_c or 0),
            "netships_piezas": float(ns_piezas or 0),
            "netships_costo": float(ns_costo or 0), "netships_retail": float(ns_retail or 0),
            "mumd_delta": float(mumd_delta or 0),
        }

    result: dict = {}
    for gkey, d in by_key.items():
        cells = d["cells"]
        empty_cell = {
            "pzas": 0.0, "pesos": 0.0, "pesos_com": 0.0, "netships_piezas": 0.0,
            "netships_costo": 0.0, "netships_retail": 0.0, "mumd_delta": 0.0,
        }

        # Serie continua Ene-2025..Dic-2025..Ene-2026..(n_mo)-2026 para MoM encadenado.
        continuous_pesos = [cells.get((2025, m), {}).get("pesos", 0.0) for m in range(1, 13)]
        continuous_pesos += [cells.get((2026, m), {}).get("pesos", 0.0) for m in range(1, n_mo + 1)]
        mom_all = [None] * len(continuous_pesos)
        for i in range(1, len(continuous_pesos)):
            mom_all[i] = _pct_change(continuous_pesos[i], continuous_pesos[i - 1])

        rows = []
        for m in range(1, 13):
            ly = cells.get((2025, m), empty_cell)
            ty = cells.get((2026, m)) if m <= n_mo else None

            # Costo/Precio/Utilidad (08-sep-2026, pedido explicito de Alberto:
            # sustituir las 3 metricas -- antes venta fisica/SKU_DLY_POS con
            # fallback a snapshot MDSE_INVENTORY -- por las de Netships/MUMD
            # ya integradas para Margen Inicial/Sostenido. SOLO cubre
            # Abarrotes y SOLO meses con embarque real (Netships es
            # episodico) -- el resto muestra s/d, ver fmtPct/fmtMoneyOrDash
            # en el frontend.
            precio_ly = _safe_div(ly["netships_retail"], ly["netships_piezas"])
            precio_ty = _safe_div(ty["netships_retail"], ty["netships_piezas"]) if ty else None
            costo_ly = _safe_div(ly["netships_costo"], ly["netships_piezas"])
            costo_ty = _safe_div(ty["netships_costo"], ty["netships_piezas"]) if ty else None

            margen_inicial_ty_pct, margen_sostenido_ty_pct = _margen_inicial_sostenido(
                ty["netships_costo"], ty["netships_retail"], ty["mumd_delta"]) if ty else (None, None)
            margen_inicial_ly_pct, margen_sostenido_ly_pct = _margen_inicial_sostenido(
                ly["netships_costo"], ly["netships_retail"], ly["mumd_delta"])

            # "Margen % LY/TY" (columna generica de la tabla) = Margen Inicial
            # -- misma formula (Retail-Costo)/Retail con precio/costo ya
            # definidos arriba, reutilizada tal cual (DRY, evita 2
            # implementaciones del mismo calculo que podrian desalinearse).
            margen_ly_pct = margen_inicial_ly_pct
            margen_ty_pct = margen_inicial_ty_pct

            # Utilidad = % de margen aplicado a la VENTA REAL en pesos del
            # periodo (no a Netships_Piezas, que son piezas RECIBIDAS, no
            # vendidas) -- asi Utilidad sigue leyendose como rentabilidad
            # sobre lo que de verdad se vendio, usando la tasa de margen
            # representativa de Netships/MUMD.
            utilidad_ty = round(margen_ty_pct / 100 * ty["pesos"], 2) if (margen_ty_pct is not None and ty) else None
            utilidad_ly = round(margen_ly_pct / 100 * ly["pesos"], 2) if margen_ly_pct is not None else None

            rows.append({
                "mes": m, "mes_label": MONTH_LABELS_ES[m - 1],
                "pesos_ly": round(ly["pesos"], 2), "pesos_ty": round(ty["pesos"], 2) if ty else None,
                "pzas_ly": round(ly["pzas"], 2), "pzas_ty": round(ty["pzas"], 2) if ty else None,
                "cr_yoy": _pct_change(ty["pesos"], ly["pesos"]) if ty else None,
                "mom_ly": mom_all[m - 1],
                "mom_ty": mom_all[12 + m - 1] if m <= n_mo else None,
                "utilidad_ly": utilidad_ly,
                "utilidad_ty": utilidad_ty,
                "margen_pct_ly": margen_ly_pct,
                "margen_pct_ty": margen_ty_pct,
                "margen_inicial_pct_ly": margen_inicial_ly_pct,
                "margen_inicial_pct_ty": margen_inicial_ty_pct,
                "margen_sostenido_pct_ly": margen_sostenido_ly_pct,
                "margen_sostenido_pct_ty": margen_sostenido_ty_pct,
                "precio_prom_ly": precio_ly, "precio_prom_ty": precio_ty,
                "costo_prom_ly": round(costo_ly, 2) if costo_ly is not None else None,
                "costo_prom_ty": round(costo_ty, 2) if costo_ty is not None else None,
                "share_com_ty": round(ty["pesos_com"] / ty["pesos"] * 100, 1) if (ty and ty["pesos"]) else None,
            })

        ytd_pzas_ty = sum(cells.get((2026, m), {}).get("pzas", 0.0) for m in range(1, n_mo + 1))
        ytd_pesos_ty = sum(cells.get((2026, m), {}).get("pesos", 0.0) for m in range(1, n_mo + 1))
        ytd_pesos_com_ty = sum(cells.get((2026, m), {}).get("pesos_com", 0.0) for m in range(1, n_mo + 1))
        ytd_netships_costo_ty = sum(cells.get((2026, m), {}).get("netships_costo", 0.0) for m in range(1, n_mo + 1))
        ytd_netships_retail_ty = sum(cells.get((2026, m), {}).get("netships_retail", 0.0) for m in range(1, n_mo + 1))
        ytd_netships_piezas_ty = sum(cells.get((2026, m), {}).get("netships_piezas", 0.0) for m in range(1, n_mo + 1))
        ytd_mumd_delta_ty = sum(cells.get((2026, m), {}).get("mumd_delta", 0.0) for m in range(1, n_mo + 1))
        ytd_pesos_ly = sum(cells.get((2025, m), {}).get("pesos", 0.0) for m in range(1, n_mo + 1))
        ytd_pzas_ly = sum(cells.get((2025, m), {}).get("pzas", 0.0) for m in range(1, n_mo + 1))
        total_pesos_ly = sum(cells.get((2025, m), {}).get("pesos", 0.0) for m in range(1, 13))
        total_pzas_ly = sum(cells.get((2025, m), {}).get("pzas", 0.0) for m in range(1, 13))
        total_netships_costo_ly = sum(cells.get((2025, m), {}).get("netships_costo", 0.0) for m in range(1, 13))
        total_netships_retail_ly = sum(cells.get((2025, m), {}).get("netships_retail", 0.0) for m in range(1, 13))
        total_netships_piezas_ly = sum(cells.get((2025, m), {}).get("netships_piezas", 0.0) for m in range(1, 13))
        total_mumd_delta_ly = sum(cells.get((2025, m), {}).get("mumd_delta", 0.0) for m in range(1, 13))

        precio_ytd = _safe_div(ytd_netships_retail_ty, ytd_netships_piezas_ty)
        costo_ytd = _safe_div(ytd_netships_costo_ty, ytd_netships_piezas_ty)
        margen_inicial_ytd_pct, margen_sostenido_ytd_pct = _margen_inicial_sostenido(
            ytd_netships_costo_ty, ytd_netships_retail_ty, ytd_mumd_delta_ty)
        margen_ytd_pct = margen_inicial_ytd_pct
        utilidad_ytd = round(margen_ytd_pct / 100 * ytd_pesos_ty, 2) if margen_ytd_pct is not None else None

        precio_total_ly = _safe_div(total_netships_retail_ly, total_netships_piezas_ly)
        costo_total_ly = _safe_div(total_netships_costo_ly, total_netships_piezas_ly)
        margen_inicial_total_ly_pct, margen_sostenido_total_ly_pct = _margen_inicial_sostenido(
            total_netships_costo_ly, total_netships_retail_ly, total_mumd_delta_ly)
        margen_total_ly_pct = margen_inicial_total_ly_pct
        utilidad_total_ly = round(margen_total_ly_pct / 100 * total_pesos_ly, 2) if margen_total_ly_pct is not None else None

        result[gkey] = {
            "label": d["label"],
            "rows": rows,
            "ytd_2026": {
                "pesos": round(ytd_pesos_ty, 2), "pzas": round(ytd_pzas_ty, 2),
                "precio_prom": precio_ytd, "costo_prom": round(costo_ytd, 2) if costo_ytd is not None else None,
                "margen_pct": margen_ytd_pct, "utilidad": utilidad_ytd,
                "margen_inicial_pct": margen_inicial_ytd_pct, "margen_sostenido_pct": margen_sostenido_ytd_pct,
                "cr_yoy": _pct_change(ytd_pesos_ty, ytd_pesos_ly),
                "share_com": round(ytd_pesos_com_ty / ytd_pesos_ty * 100, 1) if ytd_pesos_ty else None,
            },
            "total_2025": {
                "pesos": round(total_pesos_ly, 2), "pzas": round(total_pzas_ly, 2),
                "precio_prom": precio_total_ly, "costo_prom": round(costo_total_ly, 2) if costo_total_ly is not None else None,
                "margen_pct": margen_total_ly_pct, "utilidad": utilidad_total_ly,
                "margen_inicial_pct": margen_inicial_total_ly_pct, "margen_sostenido_pct": margen_sostenido_total_ly_pct,
            },
        }

    return result


def _rows_to_series(rows, n_mo: int, metric: str, canal: str) -> dict:
    metric_col = {
        ("pzas", "fisico"): 4, ("pesos", "fisico"): 5,
        ("pzas", "com"): 6, ("pesos", "com"): 7,
    }
    result: dict = {}
    for r in rows:
        gkey, anio, mes, label = r[0], r[1], r[2], r[3]
        if gkey not in result:
            result[gkey] = {"label": label, "y2025": [0.0] * 12, "y2026": [None] * 12}
        if canal == "total":
            val = (r[metric_col[(metric, "fisico")]] or 0) + (r[metric_col[(metric, "com")]] or 0)
        else:
            val = r[metric_col[(metric, canal)]] or 0
        bucket = "y2025" if anio == 2025 else "y2026"
        idx = mes - 1
        if bucket == "y2026" and result[gkey][bucket][idx] is None:
            result[gkey][bucket][idx] = 0.0
        result[gkey][bucket][idx] = round((result[gkey][bucket][idx] or 0.0) + float(val), 2)

    for gkey, d in result.items():
        for i in range(n_mo, 12):
            d["y2026"][i] = None

        growth = [None] * 12
        for i in range(n_mo):
            ly = d["y2025"][i]
            ty = d["y2026"][i] or 0.0
            growth[i] = round((ty - ly) / ly * 100, 2) if ly else None
        d["growth"] = growth

        sum_ty = sum(v for v in d["y2026"][:n_mo] if v is not None)
        sum_ly_ytd = sum(d["y2025"][:n_mo])
        d["growth_pct"] = ((sum_ty - sum_ly_ytd) / sum_ly_ytd * 100) if sum_ly_ytd else None
        d["total_2026"] = round(sum_ty, 2)
        d["total_2025"] = round(sum(d["y2025"]), 2)

    return result



