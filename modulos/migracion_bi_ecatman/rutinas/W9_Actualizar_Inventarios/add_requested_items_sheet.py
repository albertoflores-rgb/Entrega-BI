"""Agrega una hoja con los artículos solicitados al ejercicio EFI."""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill

WORKBOOK = Path(__file__).resolve().parent / "Ejercicio_Inventario_Abarrotes_Formato_EFI_20261104.xlsx"
OUTPUT = Path(__file__).resolve().parent / "Ejercicio_Inventario_Abarrotes_Formato_EFI_20261104_con_items.xlsx"
SOURCE_SHEET = "Disponibilidad_EFI_Formato"
TARGET_SHEET = "Items_Solicitados"
ITEMS = (
    "981055217", "981057320", "981057319", "981059031", "981054988",
    "981053628", "981055144", "981055684", "981057360", "981055358",
    "981056859", "980029808", "981001030", "981058432", "981056849",
    "981057020", "981057019", "981052331", "981054599", "981056763",
    "981043783", "981058866", "981014170", "981055231", "981011798",
    "981057365", "981022470", "981058152", "981058449", "981054214",
    "981057328", "981059407", "981060235", "981058331", "981054865",
    "981059790", "981058129",
)


def normalize(value: object) -> str:
    text = str(value).strip()
    return text[:-2] if text.endswith(".0") else text


def main() -> int:
    book = load_workbook(WORKBOOK)
    source = book[SOURCE_SHEET]
    if TARGET_SHEET in book.sheetnames:
        del book[TARGET_SHEET]
    target = book.create_sheet(TARGET_SHEET)
    rows = list(source.iter_rows(values_only=True))
    headers = tuple(rows[0])
    item_index = headers.index("Item number")
    requested = set(ITEMS)
    target.append(headers)
    for cell in target[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    matches = []
    found = set()
    for row in rows[1:]:
        item = normalize(row[item_index])
        if item in requested:
            target.append(row)
            matches.append(item)
            found.add(item)
    target.freeze_panes = "A2"
    target.auto_filter.ref = target.dimensions
    book.save(OUTPUT)
    missing = [item for item in ITEMS if item not in found]
    print(f"Salida: {OUTPUT}")
    print(f"Hoja: {TARGET_SHEET}")
    print(f"Solicitados: {len(ITEMS)}")
    print(f"Encontrados: {len(found)}")
    print(f"Filas agregadas: {len(matches)}")
    print(f"No encontrados: {', '.join(missing) if missing else 'ninguno'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
