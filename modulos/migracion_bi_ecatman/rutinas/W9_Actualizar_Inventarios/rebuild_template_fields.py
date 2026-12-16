"""Reconstruye campos sobre un libro Excel existente sin destruir su diseño."""
from __future__ import annotations

import datetime as dt
import logging
import unicodedata
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from build_inventario_plano_test import dsv_numeric, excel_value, key


def _text(value: Any) -> str:
    return str(value or "").strip()


def _header_map(sheet, row: int) -> dict[str, int]:
    return {
        _text(sheet.cell(row, column).value).lower(): column
        for column in range(1, sheet.max_column + 1)
        if _text(sheet.cell(row, column).value)
    }


def _find_headers(sheet) -> tuple[int, dict[str, int]]:
    for row in range(1, min(sheet.max_row, 10) + 1):
        headers = _header_map(sheet, row)
        if "item_nbr" in headers or "item nbr" in headers:
            return row, headers
    raise ValueError("La plantilla no contiene Item_Nbr en sus primeras 10 filas")


def _source_value(source: dict[str, Any], header: str) -> Any:
    lowered = header.lower()
    if lowered == "promos activas":
        values = []
        for name, value in source.items():
            name_text = str(name).lower()
            if not name_text.startswith("historico_"):
                continue
            if not any(token in name_text for token in ("promo", "promoc", "offer")):
                continue
            text = _text(value)
            if text and text not in values:
                values.append(text)
        return " | ".join(values)
    aliases = {
        "item nbr": "Item_Nbr",
        "item_nbr": "Item_Nbr",
        "sub cat nbr": "Sub_Cat_Nbr",
        "sub_cat_nbr": "Sub_Cat_Nbr",
    }
    source_key = aliases.get(lowered, header)
    if source_key in source:
        return source[source_key]
    for name, value in source.items():
        if str(name).lower() == lowered:
            return value
    return ""


TOTAL_HEADERS = {"inventario total", "oh opd + dsv + fc", "oh opd + dsv"}
DSV_HEADERS = {"inventario_dsv", "dsv oh"}
RETAIL_TOTAL_HEADERS = {"oh retail mxn opd + dsv + fc"}
CATEGORY_COLUMN = 6  # Contrato Inventario Plano: Cat_Nbr es la columna F.
VALIDATION_HEADERS = {
    "validacion precio sitio": "Validación precio sitio",
    "precio en sitio": "Precio en sitio",
    "liga sitio": "Liga sitio",
    "visible en sitio": "Visible en sitio",
    "disponibilidad sitio": "Disponibilidad sitio",
    "resultado lectura sitio": "Resultado lectura sitio",
    "notas validacion sitio": "Notas validación sitio",
}


def _normalized_header(value: Any) -> str:
    text = _text(value).lower()
    return "".join(char for char in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(char))


def _repair_category_header(sheet, header_row: int, headers: dict[str, int]) -> dict[str, int]:
    """Repara el encabezado contractual de categoría si quedó vacío.

    Algunas ediciones manuales de la plantilla borraron el texto de F2, aunque
    la columna siguió siendo la de categoría. Sin esta reparación el campo se
    excluye de ``managed_headers`` y se conserva como una columna anónima.
    """
    if "cat_nbr" not in headers and not _text(sheet.cell(header_row, CATEGORY_COLUMN).value):
        sheet.cell(header_row, CATEGORY_COLUMN).value = "Cat_Nbr"
        headers["cat_nbr"] = CATEGORY_COLUMN
    return headers


def _total(item: dict[str, Any], dsv_value: Any) -> float:
    """Calcula piezas OPD + DSV + FC con la excepción de subcategorías 91/97."""
    subcategory = _text(item.get("Sub_Cat_Nbr")).split(".", 1)[0]
    fields = [
        dsv_value,
        item.get("OH_FC_MX"),
        item.get("OH_FC_MTY"),
        item.get("OH_CP_Total"),
        item.get("OH_CP_JDM_Total"),
        item.get("OH_CP_SF_Total"),
    ]
    if subcategory not in {"91", "97"}:
        fields.insert(0, item.get("OH_Club"))
    return sum(float(value or 0) for value in fields)


def _retail_total(item: dict[str, Any], dsv_value: Any) -> float:
    """Suma los campos retail existentes aplicando la regla de Club/CP."""
    subcategory = _text(item.get("Sub_Cat_Nbr")).split(".", 1)[0]
    fields = [
        item.get("OH_Retail_FC_MX_MXN"),
        item.get("OH_Retail_FC_MTY_MXN"),
        item.get("OH_CP_Retail_MXN"),
        item.get("OH_CP_JDM_Retail_MXN"),
        item.get("OH_CP_SF_Retail_MXN"),
    ]
    if subcategory not in {"91", "97"}:
        fields.insert(0, item.get("OH_Retail_Club_MXN"))
    return sum(float(value or 0) for value in fields)


def _clear_values(sheet, first_row: int, last_row: int, columns: list[int]) -> None:
    for row in range(first_row, last_row + 1):
        for column in columns:
            sheet.cell(row, column).value = None


def rebuild(
    template: Path,
    output: Path,
    inventory: list[dict[str, Any]],
    dsv_headers: list[str],
    dsv_rows: list[dict[str, Any]],
    metadata: dict[str, Any] | None = None,
    delivery_by_item: dict[str, dict[str, Any]] | None = None,
) -> dict[str, int]:
    """Escribe datos en ``template`` y conserva estilos, merges y dimensiones."""
    if not template.is_file():
        raise FileNotFoundError(f"No existe plantilla modificada: {template}")

    workbook = load_workbook(template, read_only=False, data_only=False)
    try:
        plano = workbook["Inventario Plano"]
        header_row, headers = _find_headers(plano)
        headers = _repair_category_header(plano, header_row, headers)
        existing_normalized = {_normalized_header(header): column for header, column in headers.items()}
        for normalized, display in VALIDATION_HEADERS.items():
            if normalized not in existing_normalized:
                column = plano.max_column + 1
                plano.cell(header_row, column).value = display
                headers[display.lower()] = column
                existing_normalized[normalized] = column
        first_data_row = header_row + 1
        old_last_row = plano.max_row
        validation_columns = {
            header: column for header, column in headers.items()
            if _normalized_header(header) in VALIDATION_HEADERS
        }
        validation_by_item = {}
        item_column = headers.get("item_nbr") or headers.get("item nbr")
        if validation_columns and item_column:
            for row in range(first_data_row, old_last_row + 1):
                item_key = key(plano.cell(row, item_column).value)
                if item_key:
                    validation_by_item[item_key] = {
                        header: plano.cell(row, column).value
                        for header, column in validation_columns.items()
                    }
        _clear_values(plano, first_data_row, old_last_row, list(headers.values()))

        dsv_sheet = workbook["DSV"]
        dsv_header_row = 1
        dsv_map = _header_map(dsv_sheet, dsv_header_row)
        dsv_by_upc = {key(row.get("UPC")): row for row in dsv_rows if key(row.get("UPC"))}
        dsv_last_row = dsv_sheet.max_row
        _clear_values(dsv_sheet, dsv_header_row + 1, dsv_last_row, list(dsv_map.values()))
        for column, header in enumerate(dsv_headers, start=1):
            dsv_sheet.cell(dsv_header_row, column).value = header
        for row_number, record in enumerate(dsv_rows, start=dsv_header_row + 1):
            for column, header in enumerate(dsv_headers, start=1):
                value = record.get(header, "")
                dsv_sheet.cell(row_number, column).value = (
                    dsv_numeric(value) if header.strip().upper() == "UPC" else excel_value(value)
                )

        total_column = (
            headers.get("inventario total")
            or headers.get("oh opd + dsv + fc")
            or headers.get("oh opd + dsv")
        )
        dsv_column = headers.get("inventario_dsv") or headers.get("dsv oh")
        if total_column is None or dsv_column is None:
            raise ValueError("La plantilla requiere Inventario Total e Inventario_DSV")

        delivery_matches = 0
        matches = 0
        delivery_columns = {
            "tipos de entrega": "Tipos de Entrega",
            "principal taxonomy": "Principal taxonomy",
            "estatus ecommerce": "Estatus eCommerce",
            "revision reglas delivery": "Revisión reglas delivery",
        }
        for row_number, item in enumerate(inventory, start=first_data_row):
            item_key = key(item.get("Item_Nbr"))
            delivery = (delivery_by_item or {}).get(item_key, {})
            delivery_matches += bool(delivery)
            upc = key(item.get("UPC") or item.get("UPC_Nbr") or item_key)
            dsv_record = dsv_by_upc.get(upc, {})
            dsv_value = dsv_numeric(dsv_record.get("Inventario", 0))
            matches += bool(dsv_record)
            for header, column in headers.items():
                value = _source_value(item, header)
                if header == "item_nbr":
                    value = item_key
                elif header in DSV_HEADERS:
                    value = dsv_value
                elif header in TOTAL_HEADERS:
                    value = _total(item, dsv_value)
                elif header in RETAIL_TOTAL_HEADERS:
                    value = _retail_total(item, dsv_value)
                elif _normalized_header(header) in delivery_columns:
                    value = delivery.get(delivery_columns[_normalized_header(header)], "")
                plano.cell(row_number, column).value = excel_value(value)

        validation_records = 0
        for header, column in validation_columns.items():
            for row_number, item in enumerate(inventory, start=first_data_row):
                value = validation_by_item.get(key(item.get("Item_Nbr")), {}).get(header)
                plano.cell(row_number, column).value = value
                validation_records += bool(value not in (None, ""))

        if metadata and "Metadatos" in workbook.sheetnames:
            meta = workbook["Metadatos"]
            meta_map = _header_map(meta, 1)
            value_column = meta_map.get("valor", 2)
            for row in range(2, meta.max_row + 1):
                field = _text(meta.cell(row, 1).value)
                if field in metadata:
                    meta.cell(row, value_column).value = metadata[field]

        workbook.properties.modified = dt.datetime.now()
        workbook.save(output)
        return {
            "rows": len(inventory),
            "dsv_matches": matches,
            "delivery_matches": delivery_matches,
            "validation_columns": len(VALIDATION_HEADERS),
            "validation_nonempty_cells": validation_records,
        }
    finally:
        workbook.close()
