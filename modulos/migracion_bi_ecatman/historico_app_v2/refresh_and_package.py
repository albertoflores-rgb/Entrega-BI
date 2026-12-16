"""refresh_and_package.py -- rutina SEMANAL (viernes 10am) que
mantiene mini_app v2 al dia para compartir.

Encadena, con staging atomico (nada en vivo se toca hasta el final):
    1. pull_data.py        -> parquet base fresco (76 cat, sin margen)
    2. pull_margen_todos_deptos.py -> CSV de margen fresco (76 cat)
    3. _merge_margen.py    -> pega margen sobre la base
    4. valida el resultado (filas, cobertura de categorias)
    5. reemplaza historico_diario_combined.parquet en vivo
    6. package_zip.py      -> reconstruye el .zip para compartir

Costo real de BigQuery por corrida (pedido explicito de Alberto,
10-sep-2026, confirmado con los numeros reales enfrente):
    ~14.66 GB (pull_data)  +  ~39 GB (pull_margen, costo FIJO) = ~54 GB
Si algo falla en cualquier paso, el parquet/zip en vivo NO se tocan --
la corrida se aborta y queda log del error para diagnosticar.

Uso:
    .venv\\Scripts\\python.exe refresh_and_package.py
"""
from __future__ import annotations
import logging
import shutil
import socket
import sys
import traceback
from datetime import datetime
from pathlib import Path

APP_DIR = Path(__file__).parent
sys.path.insert(0, str(APP_DIR))

import pull_data  # noqa: E402
import pull_margen_todos_deptos  # noqa: E402
import _merge_margen  # noqa: E402
import package_zip  # noqa: E402

LIVE_PARQUET = APP_DIR / "historico_diario_combined.parquet"
BACKUP_PARQUET = APP_DIR / "historico_diario_combined.parquet.bak"
LOG_PATH = APP_DIR / "refresh_and_package.log"

TMP_BASE_PARQUET = APP_DIR / "_tmp_base.parquet"
TMP_MARGEN_CSV = APP_DIR / "_tmp_margen_todos.csv"
TMP_MERGED_PARQUET = APP_DIR / "_tmp_merged.parquet"

MIN_CATEGORIAS_ESPERADAS = 60  # guardrail: si sale MUY por debajo de 73, algo esta mal


def _cleanup_tmp() -> None:
    for f in (TMP_BASE_PARQUET, TMP_MARGEN_CSV, TMP_MERGED_PARQUET):
        f.unlink(missing_ok=True)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
    )
    log = logging.getLogger("refresh_and_package")
    start = datetime.now()
    log.info("=" * 60)
    log.info("Arrancando refresh semanal de mini_app v2")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", 8422)) == 0:
            log.warning(
                "El servidor de mini_app v2 (puerto 8422) esta corriendo. "
                "DuckDB puede tener el .parquet abierto -- si el reemplazo "
                "del archivo falla mas abajo, cierra el servidor y vuelve a correr esta rutina."
            )

    try:
        _cleanup_tmp()  # por si quedo basura de una corrida anterior fallida

        log.info("[1/4] Descargando base fresca (pull_data.py, ~14.66 GB esperado)...")
        pull_data.run(out_parquet=TMP_BASE_PARQUET, skip_if_exists=False)

        log.info("[2/4] Descargando margen fresco (pull_margen_todos_deptos.py, ~39 GB esperado)...")
        pull_margen_todos_deptos.run(out_csv=TMP_MARGEN_CSV, archive=True)

        log.info("[3/4] Mezclando margen sobre la base...")
        stats = _merge_margen.merge(TMP_BASE_PARQUET, TMP_MARGEN_CSV, TMP_MERGED_PARQUET)
        log.info(f"Stats del merge: {stats}")

        if stats["categorias_con_margen"] < MIN_CATEGORIAS_ESPERADAS:
            raise RuntimeError(
                f"Guardrail: solo {stats['categorias_con_margen']} categorias con margen "
                f"(se esperaban >= {MIN_CATEGORIAS_ESPERADAS}). Abortando -- no se toca el parquet en vivo."
            )
        if stats["filas_salida"] != stats["filas_base"]:
            raise RuntimeError("Guardrail: el merge cambio el numero de filas -- abortando.")

        log.info("Validaciones OK -- reemplazando parquet en vivo...")
        if LIVE_PARQUET.exists():
            shutil.copy2(LIVE_PARQUET, BACKUP_PARQUET)
        shutil.move(str(TMP_MERGED_PARQUET), str(LIVE_PARQUET))

        log.info("[4/4] Reconstruyendo el .zip para compartir...")
        zip_path = package_zip.build_zip()
        zip_mb = zip_path.stat().st_size / (1024 ** 2)
        log.info(f"Zip listo: {zip_path} ({zip_mb:.1f} MB)")

        _cleanup_tmp()
        elapsed = (datetime.now() - start).total_seconds() / 60
        log.info(f"Refresh semanal completado OK en {elapsed:.1f} min.")
        return 0

    except Exception:
        log.error("FALLO el refresh semanal -- el parquet/zip en vivo NO se modificaron.")
        log.error(traceback.format_exc())
        _cleanup_tmp()
        return 1


if __name__ == "__main__":
    sys.exit(main())
