from __future__ import annotations

import csv
import shutil
from pathlib import Path
from openpyxl import load_workbook

TARGET = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\Inventarios x Item.xlsx")
OLD = Path(r"C:\Users\a0f07dn\Documents\puppy_workspace\inventarios_x_item_validado.xlsx")
CURRENT = Path(r"C:\Users\a0f07dn\Documents\puppy_workspace\_precios_sitio.csv")
BACKUP = TARGET.with_name("Inventarios x Item_pre_validaciones_20261130.xlsx")
HEADERS = [
    "Validación precio sitio", "Precio en sitio", "Liga sitio",
    "Visible en sitio", "Disponibilidad sitio", "Resultado lectura sitio",
    "Notas validación sitio",
]

def clean(value):
    return value if value is None or not isinstance(value, str) else value[:32767]

shutil.copy2(TARGET, BACKUP)
book = load_workbook(TARGET)
sheet = book["Inventario Plano"]
header_row = 2
headers = {str(sheet.cell(header_row, c).value).strip(): c for c in range(1, sheet.max_column + 1) if sheet.cell(header_row, c).value}
columns = {}
for name in HEADERS:
    column = headers.get(name)
    if column is None:
        column = sheet.max_column + 1
        sheet.cell(header_row, column).value = name
    columns[name] = column
item_column = headers.get("Item_Nbr", 1)

old_data = {}
if OLD.exists():
    old_book = load_workbook(OLD, read_only=True, data_only=True)
    old_sheet = old_book["Inventario Plano"]
    old_headers = {str(old_sheet.cell(1, c).value).strip(): c for c in range(1, old_sheet.max_column + 1) if old_sheet.cell(1, c).value}
    old_item = old_headers.get("Item_Nbr", 1)
    for row in old_sheet.iter_rows(min_row=2, values_only=True):
        key = str(row[old_item - 1]).strip() if row[old_item - 1] is not None else ""
        if key:
            old_data[key] = {
                "Precio en sitio": row[old_headers["Precio en sitio"] - 1] if "Precio en sitio" in old_headers else None,
                "Liga sitio": row[old_headers["Liga"] - 1] if "Liga" in old_headers else None,
                "Visible en sitio": row[old_headers["Visible en sitio"] - 1] if "Visible en sitio" in old_headers else None,
                "Disponibilidad sitio": row[old_headers["Disponibilidad"] - 1] if "Disponibilidad" in old_headers else None,
                "Resultado lectura sitio": row[old_headers["Resultado lectura"] - 1] if "Resultado lectura" in old_headers else None,
                "Notas validación sitio": row[old_headers["Notas"] - 1] if "Notas" in old_headers else None,
            }
    old_book.close()

current = {}
if CURRENT.exists():
    with CURRENT.open(encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            current[str(record.get("item_id", "")).strip()] = record

rows = 0
old_matches = 0
current_matches = 0
for row in range(header_row + 1, sheet.max_row + 1):
    rows += 1
    item = str(sheet.cell(row, item_column).value or "").strip()
    values = old_data.get(item, {})
    if values:
        old_matches += 1
    record = current.get(item)
    if record:
        current_matches += 1
        price = record.get("precio_sitio") or None
        values.update({
            "Precio en sitio": float(price) if price else None,
            "Visible en sitio": record.get("estado") or None,
            "Disponibilidad sitio": record.get("estado") or None,
            "Resultado lectura sitio": "OK - lectura actual disponible" if price else "SIN PRECIO OBSERVADO",
            "Notas validación sitio": "Fuente _precios_sitio.csv; corte disponible" if price else "Sin precio observado",
        })
    if values:
        values["Validación precio sitio"] = "VALIDADO" if values.get("Precio en sitio") not in (None, "") else "SIN LECTURA ACTUAL"
    for name, column in columns.items():
        sheet.cell(row, column).value = clean(values.get(name))

book.save(TARGET)
print(f"rows={rows} old_matches={old_matches} current_matches={current_matches} columns_added={len(HEADERS)}")
print(f"target={TARGET}")
print(f"backup={BACKUP}")
