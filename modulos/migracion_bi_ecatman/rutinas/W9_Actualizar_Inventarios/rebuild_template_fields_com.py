"""Reconstruye campos usando Excel COM para conservar extensiones nativas."""
from __future__ import annotations

import datetime as dt
import decimal
import logging
import shutil
import unicodedata
from pathlib import Path
from typing import Any

import pythoncom
import win32com.client

from build_inventario_plano_test import dsv_numeric, key
from rebuild_template_fields import (
    DSV_HEADERS,
    RETAIL_TOTAL_HEADERS,
    TOTAL_HEADERS,
    CATEGORY_COLUMN,
    _retail_total,
    _source_value,
    _text,
    _total,
)


def _headers(sheet, first_row: int, last_column: int) -> dict[str, int]:
    return {
        _text(sheet.Cells(first_row, col).Value).lower(): col
        for col in range(1, last_column + 1)
        if _text(sheet.Cells(first_row, col).Value)
    }


def _find_headers(sheet, last_column: int) -> tuple[int, dict[str, int]]:
    for row in range(1, 11):
        headers = _headers(sheet, row, last_column)
        if "item_nbr" in headers or "item nbr" in headers:
            if "cat_nbr" not in headers and not _text(sheet.Cells(row, CATEGORY_COLUMN).Value):
                sheet.Cells(row, CATEGORY_COLUMN).Value = "Cat_Nbr"
                headers["cat_nbr"] = CATEGORY_COLUMN
            return row, headers
    raise ValueError("La plantilla no contiene Item_Nbr en sus primeras 10 filas")


def _last_row(sheet) -> int:
    used = sheet.UsedRange
    return used.Row + used.Rows.Count - 1


VALIDATION_HEADERS = {
    "validacion precio sitio",
    "precio en sitio",
    "liga sitio",
    "visible en sitio",
    "disponibilidad sitio",
    "resultado lectura sitio",
    "notas validacion sitio",
}


def _normalized_header(value: Any) -> str:
    text = "" if value is None else str(value).strip().lower()
    return "".join(
        char for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    )


def _is_validation_header(value: Any) -> bool:
    return _normalized_header(value) in VALIDATION_HEADERS


def _com_value(value: Any) -> Any:
    if isinstance(value, dt.date) and not isinstance(value, dt.datetime):
        return dt.datetime.combine(value, dt.time())
    if isinstance(value, decimal.Decimal):
        return float(value)
    return value


def _write_column(sheet, column: int, first_row: int, values: list[Any]) -> None:
    if not values:
        return
    matrix = tuple((_com_value(value),) for value in values)
    sheet.Range(sheet.Cells(first_row, column), sheet.Cells(first_row + len(values) - 1, column)).Value = matrix


def rebuild(template: Path, output: Path, inventory: list[dict[str, Any]],
            dsv_headers: list[str], dsv_rows: list[dict[str, Any]],
            metadata: dict[str, Any] | None = None) -> dict[str, int]:
    if not template.is_file():
        raise FileNotFoundError(f"No existe plantilla modificada: {template}")
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(template, output)
    pythoncom.CoInitialize()
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    excel.ScreenUpdating = False
    workbook = None
    try:
        workbook = excel.Workbooks.Open(str(output), UpdateLinks=0, ReadOnly=False, IgnoreReadOnlyRecommended=True)
        plano = workbook.Worksheets("Inventario Plano")
        used = plano.UsedRange
        header_row, headers = _find_headers(plano, used.Column + used.Columns.Count - 1)
        first_data_row = header_row + 1
        last_old_row = _last_row(plano)
        source_keys = {
            str(name).strip().lower()
            for item in inventory
            for name in item
            if str(name).strip()
        }
        validation_columns = {
            header: column
            for header, column in headers.items()
            if _is_validation_header(header)
        }
        item_column = headers.get("item_nbr") or headers.get("item nbr")
        validation_by_item: dict[str, dict[str, Any]] = {}
        if validation_columns and item_column:
            capture_last_column = max(validation_columns.values())
            captured = plano.Range(
                plano.Cells(first_data_row, 1),
                plano.Cells(last_old_row, capture_last_column),
            ).Value
            for row in captured:
                item_key = key(row[item_column - 1])
                if item_key:
                    validation_by_item[item_key] = {
                        header: row[column - 1]
                        for header, column in validation_columns.items()
                    }
            logging.info(
                "Validaciones de sitio capturadas por Item_Nbr: %d items, %d columnas",
                len(validation_by_item),
                len(validation_columns),
            )
        managed_headers = {
            header: column
            for header, column in headers.items()
            if not _is_validation_header(header)
            and (
                header in source_keys
                or header in {"item_nbr", "item nbr", "promos activas"}
                or header in DSV_HEADERS
                or header in TOTAL_HEADERS
                or header in RETAIL_TOTAL_HEADERS
            )
        }
        # Las columnas de validación se reconstruyen por Item_Nbr después de
        # escribir el snapshot BQ; nunca se conservan por posición de fila.
        for column in managed_headers.values():
            plano.Range(plano.Cells(first_data_row, column), plano.Cells(last_old_row, column)).ClearContents()

        dsv = workbook.Worksheets("DSV")
        dsv_used = dsv.UsedRange
        dsv_last_column = dsv_used.Column + dsv_used.Columns.Count - 1
        if dsv_last_column and dsv_used.Rows.Count > 1:
            dsv.Range(dsv.Cells(2, 1), dsv.Cells(_last_row(dsv), dsv_last_column)).ClearContents()
        for column, header in enumerate(dsv_headers, start=1):
            dsv.Cells(1, column).Value = header
        for column, header in enumerate(dsv_headers, start=1):
            values = [
                dsv_numeric(row.get(header)) if header.strip().upper() == "UPC" else row.get(header, "")
                for row in dsv_rows
            ]
            _write_column(dsv, column, 2, values)

        dsv_by_upc = {key(row.get("UPC")): row for row in dsv_rows if key(row.get("UPC"))}
        values_by_column = {column: [] for column in managed_headers.values()}
        matches = 0
        for item in inventory:
            item_key = key(item.get("Item_Nbr"))
            upc = key(item.get("UPC") or item.get("UPC_Nbr") or item_key)
            dsv_record = dsv_by_upc.get(upc, {})
            dsv_value = dsv_numeric(dsv_record.get("Inventario", 0))
            matches += bool(dsv_record)
            for header, column in managed_headers.items():
                value = _source_value(item, header)
                if header in {"item_nbr", "item nbr"}:
                    value = item_key
                elif header in DSV_HEADERS:
                    value = dsv_value
                elif header in TOTAL_HEADERS:
                    value = _total(item, dsv_value)
                elif header in RETAIL_TOTAL_HEADERS:
                    value = _retail_total(item, dsv_value)
                values_by_column[column].append(value)
        for column, values in values_by_column.items():
            _write_column(plano, column, first_data_row, values)

        if validation_columns:
            for header, column in validation_columns.items():
                values = [
                    validation_by_item.get(key(item.get("Item_Nbr")), {}).get(header)
                    for item in inventory
                ]
                _write_column(plano, column, first_data_row, values)
            logging.info(
                "Validaciones de sitio reconstruidas por Item_Nbr: %d columnas, %d filas",
                len(validation_columns),
                len(inventory),
            )

        if metadata and workbook.Worksheets.Count >= 3:
            try:
                meta = workbook.Worksheets("Metadatos")
                for row in range(2, _last_row(meta) + 1):
                    field = _text(meta.Cells(row, 1).Value)
                    if field in metadata:
                        meta.Cells(row, 2).Value = metadata[field]
            except Exception:
                pass
        workbook.Save()
        return {"rows": len(inventory), "dsv_matches": matches}
    finally:
        if workbook is not None:
            workbook.Close(SaveChanges=False)
        excel.Quit()
        pythoncom.CoUninitialize()
