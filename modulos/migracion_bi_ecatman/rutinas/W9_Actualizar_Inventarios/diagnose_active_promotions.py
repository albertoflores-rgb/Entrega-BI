"""Audita apuestas vigentes contra Historico_* en Inventario Plano."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook

from build_inventario_plano_test import (
    find_header,
    is_current_history_row,
    key,
    header_matches,
    HISTORY_TOKENS,
    STATUS_TOKENS,
    START_DATE_TOKENS,
    END_DATE_TOKENS,
)

TARGET = "981057543"
TODAY = __import__("datetime").date(2026, 11, 24)
ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / "rutinas/W9_Actualizar_Inventarios/config.json").read_text(encoding="utf-8"))
BASE = Path(CONFIG["base_dir"])
HISTORY_DIR = BASE / "Historico de Precios" / "archivo"
INVENTORY_DIR = BASE / "Inventarios"
OUTPUT = ROOT / "rutinas/W9_Actualizar_Inventarios" / "promociones_vigentes_auditoria.csv"


def latest_by_folder() -> list[Path]:
    latest: dict[Path, Path] = {}
    for path in HISTORY_DIR.rglob("*.xlsx"):
        previous = latest.get(path.parent)
        if previous is None or path.stat().st_mtime_ns > previous.stat().st_mtime_ns:
            latest[path.parent] = path
    return sorted(latest.values())


def workbook_source() -> Path:
    target = INVENTORY_DIR / "Inventarios x Item.xlsx"
    if target.is_file():
        return target
    backups = sorted(
        (ROOT / "rutinas/W9_Actualizar_Inventarios/backups").glob("Inventarios x Item_*.xlsx"),
        key=lambda path: path.stat().st_mtime_ns,
        reverse=True,
    )
    if not backups:
        raise FileNotFoundError("No hay Inventarios x Item ni backup disponible")
    return backups[0]


def inventory_status() -> tuple[dict[str, dict[str, object]], set[str]]:
    path = workbook_source()
    book = load_workbook(path, read_only=True, data_only=True)
    sheet = book["Inventario Plano"]
    rows = list(sheet.iter_rows(min_row=1, max_row=10, values_only=True))
    found = find_header(rows)
    if not found:
        raise ValueError("No se encontró encabezado Item_Nbr")
    header_row, headers = found
    normalized = [str(value or "").strip().lower() for value in headers]
    item_index = next(i for i, value in enumerate(normalized) if value in {"item_nbr", "item number", "item_number", "item", "upc", "upc_nbr"})
    history_indexes = [i for i, value in enumerate(headers) if str(value or "").startswith("Historico_")]
    status: dict[str, dict[str, object]] = {}
    keys: set[str] = set()
    for values in sheet.iter_rows(min_row=header_row + 1, values_only=True):
        item = key(values[item_index] if item_index < len(values) else None)
        if not item:
            continue
        keys.add(item)
        filled = [headers[i] for i in history_indexes if i < len(values) and values[i] not in (None, "")]
        status[item] = {"history_fields_filled": len(filled), "history_fields": " | ".join(filled)}
    book.close()
    return status, keys


def main() -> int:
    status, target_keys = inventory_status()
    audit: list[dict[str, object]] = []
    active_items: set[str] = set()
    target_rows: list[dict[str, object]] = []
    for path in latest_by_folder():
        book = load_workbook(path, read_only=True, data_only=True)
        for sheet in book.worksheets:
            sample = list(sheet.iter_rows(min_row=1, max_row=10, values_only=True))
            found = find_header(sample)
            if not found:
                continue
            header_row, headers = found
            lowered = [str(value or "").strip().lower() for value in headers]
            key_index = next((i for i, value in enumerate(lowered) if value in {"item_nbr", "item number", "item_number", "item", "upc", "upc_nbr"}), None)
            if key_index is None:
                continue
            history_indexes = [
                i for i, header in enumerate(headers)
                if header_matches(header, HISTORY_TOKENS)
                or header_matches(header, STATUS_TOKENS)
                or header_matches(header, START_DATE_TOKENS)
                or header_matches(header, END_DATE_TOKENS)
            ]
            if not history_indexes:
                continue
            rows = eligible = rejected = 0
            for values in sheet.iter_rows(min_row=header_row + 2, values_only=True):
                item = key(values[key_index] if key_index < len(values) else None)
                if not item:
                    continue
                rows += 1
                current = is_current_history_row(headers, values, today=TODAY)
                if current:
                    eligible += 1
                    active_items.add(item)
                    if item == TARGET:
                        target_rows.append({"file": path.name, "sheet": sheet.title, "values": list(values)})
                else:
                    rejected += 1
            audit.append({"file": path.name, "sheet": sheet.title, "rows": rows, "vigentes": eligible, "descartadas": rejected})
        book.close()

    mismatches = [
        {"item": item, **status.get(item, {"history_fields_filled": 0, "history_fields": ""})}
        for item in sorted(active_items & target_keys)
        if not status.get(item, {}).get("history_fields_filled", 0)
    ]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=["item", "history_fields_filled", "history_fields"])
        writer.writeheader()
        writer.writerows(mismatches)
    print(json.dumps({
        "inventory_source": str(workbook_source()),
        "folders_files_audited": len(audit),
        "active_items_in_files": len(active_items),
        "active_items_without_inventory_history_fields": len(mismatches),
        "target": TARGET,
        "target_active_rows": target_rows,
        "summary": audit,
        "output": str(OUTPUT),
    }, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
