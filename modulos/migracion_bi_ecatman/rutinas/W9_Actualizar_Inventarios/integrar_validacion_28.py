from __future__ import annotations

import glob
import json
import shutil
from pathlib import Path
from openpyxl import load_workbook

TARGET = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\Inventarios x Item.xlsx")
BACKUP = TARGET.with_name("Inventarios x Item_pre_validacion_28_20261130.xlsx")
RESULTS = Path(r"C:\Users\a0f07dn\Documents\puppy_workspace\inventario_oficial_validation_runtime")
HEADERS = {
    "validacion precio sitio": "Validación precio sitio",
    "precio en sitio": "Precio en sitio",
    "liga sitio": "Liga sitio",
    "visible en sitio": "Visible en sitio",
    "disponibilidad sitio": "Disponibilidad sitio",
    "resultado lectura sitio": "Resultado lectura sitio",
    "notas validacion sitio": "Notas validación sitio",
}

def item_key(value):
    text = "" if value is None else str(value).strip().lstrip("'")
    if text.endswith(".0") and text[:-2].isdigit():
        text = text[:-2]
    return str(int(text)) if text.isdigit() else text

shutil.copy2(TARGET, BACKUP)
results = {}
files = glob.glob(str(RESULTS / "pair_*" / "results" / "*.jsonl"))
for filename in files:
    with open(filename, encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            key = item_key(record.get("item_id"))
            if key:
                results[key] = record

book = load_workbook(TARGET)
sheet = book["Inventario Plano"]
header_row = 2
header_map = {
    str(sheet.cell(header_row, column).value).strip().lower(): column
    for column in range(1, sheet.max_column + 1)
    if sheet.cell(header_row, column).value
}
columns = {}
for normalized, display in HEADERS.items():
    column = header_map.get(normalized)
    if column is None:
        column = sheet.max_column + 1
        sheet.cell(header_row, column).value = display
    columns[normalized] = column
item_column = header_map.get("item_nbr", 1)
matched = 0
with_price = 0
for row in range(header_row + 1, sheet.max_row + 1):
    key = item_key(sheet.cell(row, item_column).value)
    record = results.get(key)
    if not record:
        continue
    matched += 1
    price = record.get("precio_sitio")
    if price not in (None, ""):
        with_price += 1
    values = {
        "validacion precio sitio": "VALIDADO" if price not in (None, "") else record.get("status"),
        "precio en sitio": price,
        "liga sitio": record.get("liga") or record.get("url"),
        "visible en sitio": record.get("visible"),
        "disponibilidad sitio": record.get("disponibilidad"),
        "resultado lectura sitio": record.get("resultado_lectura"),
        "notas validacion sitio": record.get("notas"),
    }
    for normalized, value in values.items():
        sheet.cell(row, columns[normalized]).value = value
book.save(TARGET)
print(f"result_files={len(files)} results={len(results)} matched={matched} with_price={with_price}")
print(f"target={TARGET}")
print(f"backup={BACKUP}")
