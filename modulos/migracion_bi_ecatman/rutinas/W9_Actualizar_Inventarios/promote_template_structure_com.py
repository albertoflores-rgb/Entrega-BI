"""Promueve la estructura de una plantilla de prueba al libro productivo W9."""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import pythoncom
import win32com.client


ROOT = Path(__file__).resolve().parent
TEST = ROOT / "Inventario_Plano_FORMATO_TEST.xlsx"
PROD = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\Inventarios x Item.xlsx")
BACKUPS = ROOT / "backups"
XL_PASTE_FORMATS = -4122


def main() -> int:
    if not TEST.is_file() or not PROD.is_file():
        raise FileNotFoundError("Falta la plantilla de prueba o el libro productivo")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    BACKUPS.mkdir(exist_ok=True)
    backup = BACKUPS / f"Inventarios x Item_pre_estructura_{stamp}.xlsx"
    shutil.copy2(PROD, backup)

    pythoncom.CoInitialize()
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    excel.ScreenUpdating = False
    test_book = prod_book = None
    try:
        test_book = excel.Workbooks.Open(str(TEST), UpdateLinks=0, ReadOnly=True)
        prod_book = excel.Workbooks.Open(
            str(PROD), UpdateLinks=0, ReadOnly=False, IgnoreReadOnlyRecommended=True
        )
        source = test_book.Worksheets("Inventario Plano")
        target = prod_book.Worksheets("Inventario Plano")
        columns = source.UsedRange.Column + source.UsedRange.Columns.Count - 1
        last_row = target.UsedRange.Row + target.UsedRange.Rows.Count - 1

        target.Range(target.Cells(1, 1), target.Cells(1, columns)).UnMerge()
        target.Range(target.Cells(1, 1), target.Cells(2, columns)).ClearContents()
        source.Range(source.Cells(1, 1), source.Cells(2, columns)).Copy(
            Destination=target.Range(target.Cells(1, 1), target.Cells(2, columns))
        )

        for column in range(1, columns + 1):
            target.Columns(column).ColumnWidth = source.Columns(column).ColumnWidth
            # Copiamos el formato de la fila de ejemplo únicamente en la
            # fila inicial; W9 escribirá los valores y conservará el formato
            # existente del resto del libro al publicar la salida.

        merged_groups = (
            "A1:L1", "M1:AD1", "AE1:AO1", "AR1:AW1",
            "AX1:BC1", "BD1:BI1", "BJ1:CA1", "CB1:CK1",
        )
        for merged in merged_groups:
            target.Range(merged).Merge()
        excel.CutCopyMode = False
        prod_book.Save()
        print(f"OK backup={backup}")
        print(f"OK columnas={columns} filas_existentes={last_row}")
        return 0
    finally:
        if test_book is not None:
            test_book.Close(SaveChanges=False)
        if prod_book is not None:
            prod_book.Close(SaveChanges=False)
        excel.Quit()
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    raise SystemExit(main())
