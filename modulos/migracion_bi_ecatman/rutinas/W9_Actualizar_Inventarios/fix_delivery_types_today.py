"""Corrige el libro productivo actual con Delivery Types, sin reconstruirlo."""
from __future__ import annotations

import datetime as dt
import shutil
from pathlib import Path

from openpyxl import load_workbook

from build_inventario_plano_test import key
from delivery_types import SOURCE_HEADERS, load_delivery_types

BASE = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman")
TARGET = BASE / "Inventarios" / "Inventarios x Item.xlsx"
SOURCE = BASE / "Inventarios" / "Delivery Types.xlsx"
BACKUPS = Path(__file__).resolve().parent / "backups"


def main() -> int:
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    BACKUPS.mkdir(parents=True, exist_ok=True)
    backup = BACKUPS / f"{TARGET.stem}_before_delivery_types_{stamp}{TARGET.suffix}"
    shutil.copy2(TARGET, backup)
    delivery_by_item, source_stats = load_delivery_types(SOURCE)
    workbook = load_workbook(TARGET, read_only=False, data_only=False)
    temp = TARGET.with_name(f".{TARGET.stem}_{stamp}.delivery.tmp{TARGET.suffix}")
    try:
        sheet = workbook["Inventario Plano"]
        headers = {
            str(sheet.cell(2, column).value or "").strip().casefold(): column
            for column in range(1, sheet.max_column + 1)
        }
        item_column = headers.get("item_nbr") or headers.get("item nbr")
        columns = {name: headers.get(name.casefold()) for name in SOURCE_HEADERS}
        missing = [name for name, column in columns.items() if column is None]
        if item_column is None or missing:
            raise ValueError(f"Encabezados destino faltantes: {missing}")
        matches = 0
        nonempty = 0
        for row in range(3, sheet.max_row + 1):
            item = delivery_by_item.get(key(sheet.cell(row, item_column).value))
            if item:
                matches += 1
            for name, column in columns.items():
                value = item.get(name, "") if item else ""
                sheet.cell(row, column).value = value
                nonempty += value not in (None, "")
        target_rows = sheet.max_row - 2
        workbook.properties.modified = dt.datetime.now()
        workbook.save(temp)
        temp.replace(TARGET)
    finally:
        workbook.close()
        temp.unlink(missing_ok=True)
    print({"source": SOURCE, **source_stats, "target_rows": target_rows, "matches": matches, "nonempty_cells": nonempty, "backup": backup})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
