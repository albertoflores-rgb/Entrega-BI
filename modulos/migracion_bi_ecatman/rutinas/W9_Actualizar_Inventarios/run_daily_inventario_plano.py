"""Genera y publica el snapshot plano de inventario EFI de forma atómica."""
from __future__ import annotations

import datetime as dt
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from download_dsv import download as download_dsv
from build_inventario_plano_test import (
    DEFAULT_BASE,
    DEFAULT_QUERY,
    key,
    load_dsv,
    load_history,
    query_rows,
    validate_history_downloads,
)
from rebuild_template_fields import rebuild
from catalog_enrichment import enrich_catalog_fields
from delivery_types import default_source, load_delivery_types

ROOT = Path(__file__).resolve().parent
TARGET_DIR = DEFAULT_BASE / "Inventarios"
TARGET = TARGET_DIR / "Inventarios x Item.xlsx"
LOG = ROOT / "inventario_plano_diario.log"
W6_DIR = ROOT.parent / "W6_Tableros_Ecatman_Consolidado"
W6_PYTHON = W6_DIR / ".venv" / "Scripts" / "python.exe"
W6_MAIN = W6_DIR / "main.py"


def run_w6_dashboards() -> None:
    """Reconstruye los tableros después de publicar el inventario W9."""
    if os.environ.get("W9_SKIP_W6") == "1":
        logging.info("Actualización W6 omitida por W9_SKIP_W6=1.")
        return
    if not W6_PYTHON.is_file() or not W6_MAIN.is_file():
        raise FileNotFoundError(f"W6 incompleto: {W6_PYTHON} / {W6_MAIN}")
    timeout = int(os.environ.get("W9_W6_TIMEOUT_SECONDS", "1800"))
    logging.info("Iniciando reconstrucción diaria W6: %s", W6_MAIN)
    completed = subprocess.run(
        [str(W6_PYTHON), str(W6_MAIN)],
        cwd=W6_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if completed.stdout:
        logging.info("Salida W6:\n%s", completed.stdout[-12000:])
    if completed.stderr:
        logging.warning("Advertencias W6:\n%s", completed.stderr[-12000:])
    if completed.returncode != 0:
        raise RuntimeError(f"W6 terminó con código {completed.returncode}")
    logging.info("Reconstrucción W6 terminada correctamente.")


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(LOG, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
    )
    started = dt.datetime.now()
    # Excel COM falla de forma intermitente al abrir temporales dentro de
    # OneDrive. Construimos localmente y sólo publicamos al final.
    work_dir = ROOT / ".w9_work"
    temp = work_dir / f"{TARGET.stem}_{started:%Y%m%d_%H%M%S}.tmp.xlsx"
    publish_temp = TARGET_DIR / f".{TARGET.stem}_{started:%Y%m%d_%H%M%S}.publish.tmp.xlsx"
    try:
        work_dir.mkdir(parents=True, exist_ok=True)
        TARGET_DIR.mkdir(parents=True, exist_ok=True)
        logging.info("Inicio snapshot plano EFI")
        if os.environ.get("W9_SKIP_DSV_DOWNLOAD") == "1":
            logging.info("Descarga DSV omitida por W9_SKIP_DSV_DOWNLOAD=1; se usa el snapshot local.")
        else:
            download_dsv(TARGET_DIR / "DSV")
        history_dir = ROOT.parent / "historico_precios" / "archivo"
        selected_history = validate_history_downloads(history_dir)
        logging.info(
            "Prevalidación históricos OK: %d archivos recientes (%s)",
            len(selected_history),
            " | ".join(path.name for path in selected_history),
        )
        inventory = query_rows(DEFAULT_QUERY)
        dsv_source, dsv_headers, dsv_rows = load_dsv(TARGET_DIR / "DSV")
        target_keys = {key(row.get("Item_Nbr")) for row in inventory if key(row.get("Item_Nbr"))}
        history_fields, history, history_sources = load_history(history_dir, target_keys)
        enriched_inventory, catalog_stats = enrich_catalog_fields(
            inventory,
            DEFAULT_BASE / "Catálogos BQ",
            TARGET_DIR / "auditoria_catalogo_w9.csv",
        )
        enriched_inventory = [
            {**item, **history.get(key(item.get("Item_Nbr")), {})}
            for item in enriched_inventory
        ]
        delivery_source = default_source(DEFAULT_BASE / "Inventarios")
        delivery_by_item, delivery_stats = load_delivery_types(delivery_source)
        logging.info("Cruce catálogo local: %s", catalog_stats)
        logging.info("Cruce Delivery Types: %s desde %s", delivery_stats, delivery_source)
        stats = rebuild(
            template=TARGET,
            output=temp,
            inventory=enriched_inventory,
            dsv_headers=dsv_headers,
            dsv_rows=dsv_rows,
            metadata={
                "Naturaleza": "PRODUCCIÓN; reconstrucción de campos sobre plantilla existente",
                "Fecha de generación": dt.datetime.now().isoformat(timespec="seconds"),
                "Fuente DSV": str(dsv_source),
                "Filas BQ": len(inventory),
                "Campos promoción/histórico": ", ".join(history_fields),
                "Fuentes históricos": " | ".join(history_sources) or "No encontrados",
                "Auditoría catálogo": str(TARGET_DIR / "auditoria_catalogo_w9.csv"),
                "Ítems catálogo pendientes": catalog_stats["catalog_items_unresolved"],
                "Campos catálogo completados": catalog_stats["catalog_fields_filled"],
                "Fuente Delivery Types": str(delivery_source),
                "Ítems Delivery Types fuente": delivery_stats["source_rows"],
            },
            delivery_by_item=delivery_by_item,
        )
        if not temp.is_file() or temp.stat().st_size < 1_000_000:
            raise RuntimeError(f"Temporal W9 inválido o incompleto: {temp}")
        shutil.copy2(temp, publish_temp)
        publish_temp.replace(TARGET)
        temp.unlink(missing_ok=True)
        elapsed = dt.datetime.now() - started
        logging.info("OK archivo=%s segundos=%.1f stats=%s", TARGET, elapsed.total_seconds(), stats)
        run_w6_dashboards()
        total_elapsed = dt.datetime.now() - started
        logging.info("FIN W9 + W6 OK segundos=%.1f", total_elapsed.total_seconds())
        return 0
    except Exception:
        logging.exception("ERROR; se conserva el último archivo exitoso")
        if temp.exists():
            temp.unlink()
        if publish_temp.exists():
            publish_temp.unlink()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
