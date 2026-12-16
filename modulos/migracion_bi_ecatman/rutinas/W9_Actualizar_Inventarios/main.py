"""Actualiza tablas dinamicas de los reportes de inventarios con Excel COM."""
from __future__ import annotations

import logging
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import pythoncom
import win32com.client

from config import load as load_config
from download_dsv import download as download_dsv
from merge_dsv_inventory import main as merge_dsv_main


ROOT = Path(__file__).resolve().parent
LOG_FILE = ROOT / "run.log"
BACKUP_DIR = ROOT / "backups"


def paths_from_config() -> tuple[dict[str, Path], list[Path]]:
    config = load_config()
    links = config["external_links"]
    inventory_dir = config["inventory_dir"]
    # Alcance EFI: solo el libro operativo Inventarios x Item.xlsx.
    # Detalle Inventarios.xlsx queda fuera porque sus conexiones SharePoint
    # antiguas son la causa principal de bloqueos largos en Excel COM.
    files = [
        inventory_dir / "Inventarios x Item.xlsx",
    ]
    return links, files


def setup_logging() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
    )


def backup(path: Path, stamp: str) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    destination = BACKUP_DIR / f"{path.stem}_{stamp}{path.suffix}"
    shutil.copy2(path, destination)
    return destination


def refresh_workbook(excel, path: Path, local_links: dict[str, Path]) -> tuple[int, int]:
    logging.info("Abriendo: %s", path.name)
    workbook = excel.Workbooks.Open(
        str(path), UpdateLinks=0, ReadOnly=False, IgnoreReadOnlyRecommended=True,
    )
    try:
        if workbook.LinkSources() is not None:
            for old_link in workbook.LinkSources():
                filename = Path(str(old_link).replace("/", "\\")).name
                replacement = next(
                    (target for name, target in local_links.items() if name.lower() == filename.lower()),
                    None,
                )
                if replacement and replacement.is_file():
                    workbook.ChangeLink(old_link, str(replacement), 1)
                    logging.info("Enlace externo reparado: %s -> %s", filename, replacement)

        cache_count = 0
        cache_failures = 0
        for index in range(1, workbook.PivotCaches().Count + 1):
            cache = workbook.PivotCaches().Item(index)
            try:
                cache.Refresh()
                cache_count += 1
            except Exception as exc:
                cache_failures += 1
                logging.warning("No se pudo refrescar PivotCache en %s: %s", path.name, exc)

        # No usamos RefreshAll: algunos libros apuntan a tablas externas de
        # SharePoint que pueden quedar esperando indefinidamente si OneDrive no
        # tiene el archivo disponible. Las tablas dinamicas se refrescan abajo.
        for connection in workbook.Connections:
            try:
                connection.OLEDBConnection.RefreshWithRefreshAll = False
            except Exception:
                try:
                    connection.ODBCConnection.RefreshWithRefreshAll = False
                except Exception:
                    pass

        try:
            excel.CalculateUntilAsyncQueriesDone()
        except Exception:
            pass
        time.sleep(2)

        pivot_count = 0
        pivot_failures = 0
        for sheet_index in range(1, workbook.Worksheets.Count + 1):
            sheet = workbook.Worksheets.Item(sheet_index)
            pivots = sheet.PivotTables()
            for pivot_index in range(1, pivots.Count + 1):
                pivot = pivots.Item(pivot_index)
                try:
                    pivot.RefreshTable()
                    pivot_count += 1
                except Exception as exc:
                    pivot_failures += 1
                    logging.warning("No se pudo refrescar tabla dinamica '%s': %s", pivot.Name, exc)

        excel.CalculateFull()
        workbook.Save()
        failures = cache_failures + pivot_failures
        logging.info("Guardado: %s (caches=%d, tablas_dinamicas=%d, fallos=%d)", path.name, cache_count, pivot_count, failures)
        return pivot_count, failures
    finally:
        workbook.Close(SaveChanges=False)


def main() -> int:
    setup_logging()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    logging.info("Inicio rutina W9: actualizacion de inventarios")
    excel = None
    pythoncom.CoInitialize()
    try:
        local_links, files = paths_from_config()
        missing = [str(path) for path in files if not path.is_file()]
        if missing:
            raise FileNotFoundError("Archivos faltantes: " + "; ".join(missing))

        logging.info("Descargando inventario concentrado DSV desde samsdsv.com")
        download_dsv(load_config()["dsv_dir"])

        for path in files:
            saved_backup = backup(path, stamp)
            logging.info("Backup creado: %s", saved_backup)

        if merge_dsv_main() != 0:
            raise RuntimeError("No se pudo integrar el snapshot DSV")
        # merge_dsv_main usa su propia sesión COM y la cierra al terminar.
        # Reabrimos la sesión para que Excel COM de esta rutina no falle con
        # "No se ha llamado a CoInitialize" en corridas desatendidas.
        pythoncom.CoInitialize()

        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False
        excel.ScreenUpdating = False
        excel.AskToUpdateLinks = False
        total = 0
        failures = 0
        for path in files:
            count, file_failures = refresh_workbook(excel, path, local_links)
            total += count
            failures += file_failures
        if failures:
            # El libro dinámico puede conservar consultas Power Query antiguas.
            # W10 reconstruye la salida con el query EFI y no depende de esas
            # conexiones; no bloqueamos la liberación por ese proveedor local.
            logging.warning(
                "FIN OK CON ADVERTENCIAS: %d tablas actualizadas, %d refrescos externos "
                "omitidos; W10 usará la reconstrucción por query EFI",
                total,
                failures,
            )
            return 0
        logging.info("FIN OK: %d tablas dinamicas actualizadas", total)
        return 0
    except Exception:
        logging.exception("FIN ERROR: no se completaron los reportes")
        return 1
    finally:
        if excel is not None:
            try:
                excel.Quit()
            except Exception:
                logging.exception("No se pudo cerrar Excel correctamente")
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    raise SystemExit(main())
