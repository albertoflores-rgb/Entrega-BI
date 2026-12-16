"""Integra el snapshot DSV en el libro fuente de inventarios."""
from __future__ import annotations

import csv
import logging
from pathlib import Path

import pythoncom
import win32com.client

from config import load as load_config


DSV_COLUMN = "Inventario_DSV"


def key(value) -> str:
    text = "" if value is None else str(value).strip().replace("'", "")
    return text[:-2] if text.endswith(".0") and text[:-2].isdigit() else text


def load_dsv(dsv_dir: Path) -> tuple[Path, list[str], list[list[str]], dict[str, object]]:
    files = sorted(dsv_dir.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        raise FileNotFoundError(f"No hay CSV DSV en {dsv_dir}")
    path = files[0]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or "UPC" not in rows[0] or "Inventario" not in rows[0]:
        raise ValueError(f"CSV DSV sin columnas UPC/Inventario: {path}")
    headers = list(rows[0])
    matrix = [[row.get(header, "") for header in headers] for row in rows]
    lookup = {key(row["UPC"]): row["Inventario"] or 0 for row in rows if key(row["UPC"])}
    return path, headers, matrix, lookup


def merge(workbook, dsv_dir: Path) -> tuple[int, int]:
    source, headers, rows, lookup = load_dsv(dsv_dir)
    dsv = next((s for s in workbook.Worksheets if key(s.Name).lower() == "dsv"), None)
    plano = next((s for s in workbook.Worksheets if key(s.Name).lower() == "inventario plano"), None)
    if dsv is None or plano is None:
        raise ValueError("Faltan las hojas DSV o Inventario Plano")

    # Escritura matricial: una sola llamada COM para toda la hoja DSV.
    # La versión anterior escribía celda por celda y podía tardar varios
    # minutos o dejar Excel aparentemente congelado.
    dsv.UsedRange.ClearContents()
    values = tuple(tuple(row) for row in ([headers] + rows))
    last_row = len(values)
    last_column = len(headers)
    target = dsv.Range(dsv.Cells(1, 1), dsv.Cells(last_row, last_column))
    target.Value = values
    logging.info("DSV escrito por matriz: %d filas x %d columnas", last_row, last_column)

    used = plano.UsedRange
    header_row = item_col = dsv_col = None
    for row in range(1, min(10, used.Rows.Count) + 1):
        for col in range(1, used.Columns.Count + 1):
            name = key(plano.Cells(row, col).Value).lower()
            if name == "item_nbr":
                header_row, item_col = row, col
            elif name == DSV_COLUMN.lower():
                header_row, dsv_col = row, col
    if header_row is None or item_col is None:
        raise ValueError("No se encontró Item_Nbr en Inventario Plano")
    if dsv_col is None:
        dsv_col = used.Column + used.Columns.Count
        plano.Cells(header_row, dsv_col).Value = DSV_COLUMN

    last_row = used.Row + used.Rows.Count - 1
    item_range = plano.Range(plano.Cells(header_row + 1, item_col), plano.Cells(last_row, item_col)).Value
    output = tuple((lookup.get(key(row[0] if isinstance(row, tuple) else row), 0),) for row in item_range)
    plano.Range(plano.Cells(header_row + 1, dsv_col), plano.Cells(last_row, dsv_col)).Value = output

    # Regla operativa única para Inventario Total:
    # subcategorías 91/97 excluyen Club; el resto incluye Club + DSV + FC.
    headers = {
        key(plano.Cells(header_row, col).Value).lower(): col
        for col in range(1, used.Columns.Count + 1)
    }
    headers[DSV_COLUMN.lower()] = dsv_col
    total_col = next((headers.get(name) for name in ("inventario total", "oh total", "oh opd + dsv") if headers.get(name)), None)
    subcat_col = headers.get("sub_cat_nbr") or headers.get("sub categoria")
    club_col = headers.get("oh_club")
    fc_mx_col = headers.get("oh_fc_mx")
    fc_mty_col = headers.get("oh_fc_mty")
    if all((total_col, subcat_col, club_col, fc_mx_col, fc_mty_col)):
        def offset(column: int) -> int:
            return column - total_col
        formula = (
            f'=IF(OR(RC[{offset(subcat_col)}]="91",RC[{offset(subcat_col)}]="97"),'
            f'SUM(RC[{offset(dsv_col)}],RC[{offset(fc_mx_col)}],RC[{offset(fc_mty_col)}]),'
            f'SUM(RC[{offset(club_col)}],RC[{offset(dsv_col)}],RC[{offset(fc_mx_col)}],RC[{offset(fc_mty_col)}]))'
        )
        plano.Range(plano.Cells(header_row + 1, total_col), plano.Cells(last_row, total_col)).FormulaR1C1 = formula
        logging.info("Inventario Total recalculado con regla subcategorías 91/97 en %d filas", last_row - header_row)
    else:
        logging.warning("No se pudo aplicar fórmula de Inventario Total: faltan columnas en Inventario Plano")

    matches = sum(value[0] != 0 for value in output)
    logging.info("DSV %s: %d filas, %d matches", source.name, len(rows), matches)
    return len(rows), matches


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    source_path = config["inventory_dir"] / "Inventarios x Item.xlsx"
    pythoncom.CoInitialize()
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    workbook = None
    try:
        workbook = excel.Workbooks.Open(str(source_path), UpdateLinks=0, ReadOnly=False, IgnoreReadOnlyRecommended=True)
        merge(workbook, config["dsv_dir"])
        workbook.Save()
        return 0
    finally:
        if workbook is not None:
            workbook.Close(SaveChanges=False)
        excel.Quit()
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    raise SystemExit(main())
