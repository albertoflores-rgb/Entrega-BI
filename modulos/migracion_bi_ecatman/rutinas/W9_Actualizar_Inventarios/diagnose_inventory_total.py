from pathlib import Path
from openpyxl import load_workbook

root = Path.home() / "OneDrive - Walmart Inc"
files = [p for p in root.rglob("Inventarios x Item.xlsx") if "E-Catman" in str(p) and "Inventarios" in str(p)]
path = max(files, key=lambda p: p.stat().st_mtime_ns)
book = load_workbook(path, read_only=True, data_only=True)
sheet = book["Inventario Plano"]
iterator = sheet.iter_rows(values_only=True)
header = None
for row in iterator:
    normalized = [str(v or "").strip() for v in row]
    if "Item_Nbr" in normalized:
        header = normalized
        break
if header is None:
    raise RuntimeError("No se encontró encabezado Item_Nbr")
idx = {name: header.index(name) for name in ("Item_Nbr", "Inventario Total", "OH_Club", "Inventario_DSV", "OH_FC_MX", "OH_FC_MTY")}
rows = 0
mismatches = 0
max_delta = 0.0
examples = []
for row in iterator:
    item = row[idx["Item_Nbr"]]
    if item in (None, ""):
        continue
    rows += 1
    total = float(row[idx["Inventario Total"]] or 0)
    expected = sum(float(row[idx[name]] or 0) for name in ("OH_Club", "Inventario_DSV", "OH_FC_MX", "OH_FC_MTY"))
    delta = abs(total - expected)
    if delta > 0.005:
        mismatches += 1
        max_delta = max(max_delta, delta)
        if len(examples) < 5:
            examples.append((item, total, expected, total - expected))
print("archivo", path)
print("filas", rows)
print("mismatches", mismatches)
print("max_delta", max_delta)
print("examples", examples)
book.close()
