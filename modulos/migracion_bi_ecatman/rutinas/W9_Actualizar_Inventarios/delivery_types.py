"""Carga y cruza los atributos operativos de Delivery Types por Item_Nbr."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from build_inventario_plano_test import excel_value, key

SOURCE_HEADERS = (
    "Tipos de Entrega",
    "Principal taxonomy",
    "Estatus eCommerce",
    "Revisión reglas delivery",
)


def _text(value: Any) -> str:
    return str(value or "").strip()


def _find_header_row(sheet) -> tuple[int, dict[str, int]]:
    for row in range(1, min(sheet.max_row, 10) + 1):
        headers = {
            _text(sheet.cell(row, column).value).casefold(): column
            for column in range(1, sheet.max_column + 1)
            if _text(sheet.cell(row, column).value)
        }
        if "item_nbr" in headers or "item nbr" in headers:
            return row, headers
    raise ValueError("Delivery Types.xlsx no contiene Item_Nbr en sus primeras 10 filas")


def load_delivery_types(path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    """Devuelve registros por Item_Nbr y estadísticas de carga."""
    if not path.is_file():
        raise FileNotFoundError(f"No existe fuente Delivery Types: {path}")
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["Inventario Plano"]
        header_row, headers = _find_header_row(sheet)
        item_column = headers.get("item_nbr") or headers.get("item nbr")
        source_aliases = {
            "Tipos de Entrega": ("tipos de entrega",),
            "Principal taxonomy": ("principal taxonomy",),
            "Estatus eCommerce": ("estatus ecommerce",),
            # El export fechado usa "Regla"; el libro productivo lo expone
            # como "Revisión reglas delivery".
            "Revisión reglas delivery": ("revisión reglas delivery", "regla"),
        }
        source_columns = {
            name: next((headers.get(alias) for alias in aliases if headers.get(alias)), None)
            for name, aliases in source_aliases.items()
        }
        missing = [name for name, column in source_columns.items() if column is None]
        if item_column is None or missing:
            raise ValueError(f"Encabezados faltantes en Delivery Types: {missing}")
        records: dict[str, dict[str, Any]] = {}
        duplicates = 0
        for row in sheet.iter_rows(min_row=header_row + 1, values_only=True):
            item_key = key(row[item_column - 1] if item_column <= len(row) else None)
            if not item_key:
                continue
            if item_key in records:
                duplicates += 1
            records[item_key] = {
                name: excel_value(row[column - 1] if column <= len(row) else None)
                for name, column in source_columns.items()
            }
        return records, {"source_rows": len(records), "source_duplicates": duplicates}
    finally:
        workbook.close()


def default_source(base_dir: Path) -> Path:
    """Selecciona el Delivery Types más reciente sin depender de un nombre fijo."""
    exact = base_dir / "Delivery Types.xlsx"
    if exact.is_file():
        return exact
    candidates = [
        path for path in base_dir.glob("*.xlsx")
        if "delivery" in path.name.casefold() and "type" in path.name.casefold()
    ]
    if not candidates:
        raise FileNotFoundError(f"No existe archivo Delivery Types en {base_dir}")
    return max(candidates, key=lambda path: path.stat().st_mtime_ns)
