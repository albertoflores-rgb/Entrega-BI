"""Integra Margen Inicial (Netships) y Margen Sostenido (MUMD) al
parquet diario base -- pedido explicito de Alberto 08-sep-2026.

ACTUALIZADO 10-sep-2026 (fix pedido explicito de Alberto: mini_app v2
no traia margen/costo/precio/utilidad para los departamentos que no
son Abarrotes): el CSV fuente ahora cubre las 76 categorias reales
(TODO el negocio, no solo las 6 de Abarrotes) -- ver
pull_margen_todos_deptos.py. Dry-run confirmado ANTES de correr esa
query (bigquery-explorer): el costo es FIJO (~39 GB) sin importar el
filtro de categoria (WEEKLY_STORE_SHIPS/SKU_TY_DLY_MUMD se escanean
completos de cualquier forma).

Refactorizado a funcion `merge()` para que refresh_and_package.py
pueda encadenar pull_data -> pull_margen -> merge -> package sin pisar
nada en vivo hasta que las 4 etapas terminen bien (staging atomico).
"""
from __future__ import annotations
import shutil
from pathlib import Path

import duckdb

APP_DIR = Path(__file__).parent
PARQUET_PATH = APP_DIR / "historico_diario_combined.parquet"
BACKUP_PATH = APP_DIR / "historico_diario_combined.parquet.bak"

# Columnas BASE explicitas que siempre produce pull_data.py -- listarlas
# a mano (en vez de SELECT *) evita chocar/duplicar columnas si algun
# dia el parquet de entrada trae un merge de margen viejo pegado (nos
# paso una vez, ver CHANGELOG 10-sep-2026).
BASE_COLS = (
    "Fecha, Anio, Mes, Dia, CAT_NBR, CAT_NOMBRE, SUBCAT_NBR, SUBCAT_NOMBRE, "
    "ITEM_NBR, ITEM_DESC_1, Venta_Pzas_Fisico, Venta_Pesos_Fisico, "
    "Venta_Pzas_Com, Venta_Pesos_Com, Costo_x_Pzas_Fisico, "
    "PrecioLista_x_Pzas_Fisico, Costo_Unit_Snapshot, Precio_Venta_Snapshot"
)


def merge(base_parquet: Path, csv_path: Path, out_parquet: Path) -> dict:
    """Pega el CSV de margen sobre el parquet base y escribe el
    resultado en `out_parquet`. No toca el parquet en vivo -- eso lo
    decide el caller (refresh_and_package.py) despues de validar."""
    con = duckdb.connect()
    con.execute(f"CREATE VIEW base AS SELECT {BASE_COLS} FROM read_parquet('{base_parquet.as_posix()}')")
    con.execute(f"""
        CREATE VIEW margen AS
        SELECT
            CAST(Fecha AS DATE) AS Fecha,
            ITEM_NBR,
            Netships_Piezas, Netships_Costo_x_Pzas, Netships_Retail_x_Pzas,
            MUMD_Piezas, MUMD_Retail_Delta, MD_Retail_Delta, MU_Retail_Delta
        FROM read_csv_auto('{csv_path.as_posix()}')
    """)

    n_base = con.execute("SELECT COUNT(*) FROM base").fetchone()[0]
    n_margen = con.execute("SELECT COUNT(*) FROM margen").fetchone()[0]

    con.execute(f"""
        COPY (
            SELECT
                b.*,
                m.Netships_Piezas, m.Netships_Costo_x_Pzas, m.Netships_Retail_x_Pzas,
                m.MUMD_Piezas, m.MUMD_Retail_Delta, m.MD_Retail_Delta, m.MU_Retail_Delta
            FROM base b
            LEFT JOIN margen m ON b.Fecha = m.Fecha AND b.ITEM_NBR = m.ITEM_NBR
        ) TO '{out_parquet.as_posix()}' (FORMAT PARQUET)
    """)

    n_check = con.execute(f"SELECT COUNT(*) FROM read_parquet('{out_parquet.as_posix()}')").fetchone()[0]
    n_con_margen = con.execute(f"""
        SELECT COUNT(*) FROM read_parquet('{out_parquet.as_posix()}')
        WHERE Netships_Piezas IS NOT NULL AND Netships_Piezas <> 0
    """).fetchone()[0]
    n_cats_margen = con.execute(f"""
        SELECT COUNT(DISTINCT CAT_NBR) FROM read_parquet('{out_parquet.as_posix()}')
        WHERE Netships_Piezas IS NOT NULL AND Netships_Piezas <> 0
    """).fetchone()[0]
    con.close()

    if n_check != n_base:
        raise RuntimeError(f"Merge invalido: {n_check} filas de salida vs {n_base} filas base (deberian ser iguales).")

    return {
        "filas_base": n_base,
        "filas_margen_csv": n_margen,
        "filas_salida": n_check,
        "filas_con_margen": n_con_margen,
        "categorias_con_margen": n_cats_margen,
    }


if __name__ == "__main__":
    # Uso manual (como antes de 10-sep-2026): pega el CSV mas reciente
    # de bigquery_results/ sobre el parquet en vivo, con backup previo.
    csv_candidates = sorted(
        Path(r"C:\Users\a0f07dn\Documents\puppy_workspace\bigquery_results").glob(
            "margen_inicial_sostenido_diario_*_todos.csv"
        )
    )
    if not csv_candidates:
        raise SystemExit("No hay ningun CSV de margen en bigquery_results/ -- corre pull_margen_todos_deptos.py primero.")
    csv_path = csv_candidates[-1]
    print(f"Usando CSV: {csv_path}")

    if not BACKUP_PATH.exists():
        shutil.copy2(PARQUET_PATH, BACKUP_PATH)
        print(f"Backup creado: {BACKUP_PATH}")

    out_path = APP_DIR / "historico_diario_combined_new.parquet"
    stats = merge(PARQUET_PATH, csv_path, out_path)
    print(stats)
    print(f"Revisa '{out_path.name}' y si todo bien, reemplaza a mano '{PARQUET_PATH.name}'.")
