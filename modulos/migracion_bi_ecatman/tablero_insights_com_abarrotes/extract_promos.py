# -*- coding: utf-8 -*-
"""Extrae la hoja Historico de promos (filtrada a Abarrotes) a CSV."""
import sys, os, csv, pathlib
sys.stdout.reconfigure(encoding='utf-8')
import openpyxl

ABARROTES_CATS = {41, 43, 46, 49, 53, 68}

onedrive_root = pathlib.Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc")
base_promos = next(onedrive_root.rglob("Promos Activas"))

# Busca el archivo "Historico Abarrotes ...xlsx" mas RECIENTE entre TODAS
# las subcarpetas de mes (Mayo, Junio, Julio, Agosto, Septiembre, ...) en
# vez de quemar a mano el nombre del mes -- asi la rutina no necesita
# editarse cada vez que Merch sube un nuevo corte (nos mordio en
# sep-2026: quedo apuntando a "Agosto" mientras ya existia el corte de
# Septiembre, 7-sep-2026).
octubre_dir = base_promos / "10.- Octubre" / "Historicos de precios"
preferidas = [f for f in octubre_dir.glob("*.xlsx") if "abarrotes" in f.name.lower()]
if preferidas:
    candidatos = preferidas
else:
    candidatos = [
        f for sub in base_promos.iterdir() if sub.is_dir()
        for f in sub.iterdir()
        if f.is_file() and f.name.startswith("Hist") and f.suffix.lower() == ".xlsx"
    ]
if not candidatos:
    raise FileNotFoundError(f"No se encontro ningun archivo 'Historico...xlsx' bajo {base_promos}")
path = max(candidatos, key=lambda f: f.stat().st_mtime)
print("Leyendo (mas reciente de", len(candidatos), "candidatos):", path)

wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
ws = wb["Histórico"]

rows_iter = ws.iter_rows(min_row=2, values_only=True)
header = next(rows_iter)
header = [h if h else f"col{i}" for i, h in enumerate(header)]
print("Header:", header)
cat_index = next(
    (i for i, name in enumerate(header) if str(name).strip().upper() in {"CAT", "CATEGORIA", "CAT_NBR"}),
    0,
)

out_rows = []
for r in rows_iter:
    if not r or all(value is None for value in r):
        continue
    try:
        cat = int(r[cat_index])
    except (TypeError, ValueError, IndexError):
        continue
    if cat not in ABARROTES_CATS:
        continue
    out_rows.append(r)

print("Columna categoria:", header[cat_index])
print("Filas Abarrotes en Historico:", len(out_rows))

out_path = "promos_historico_abarrotes.csv"
with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(header[:len(header)])
    for r in out_rows:
        writer.writerow(r)
print("Guardado:", out_path)
