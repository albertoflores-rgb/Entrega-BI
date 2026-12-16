"""Muestra todas las filas de apuesta del item objetivo y su vigencia."""
from pathlib import Path
import json
from openpyxl import load_workbook
from build_inventario_plano_test import find_header, is_current_history_row, key

ROOT = Path(__file__).resolve().parents[2]
config = json.loads((ROOT / "rutinas/W9_Actualizar_Inventarios/config.json").read_text(encoding="utf-8"))
folder = Path(config["base_dir"]) / "Historico de Precios" / "archivo"
today = __import__("datetime").date(2026, 11, 24)
latest = {}
for path in folder.rglob("*.xlsx"):
    old = latest.get(path.parent)
    if old is None or path.stat().st_mtime_ns > old.stat().st_mtime_ns:
        latest[path.parent] = path
result = []
for path in sorted(latest.values()):
    book = load_workbook(path, read_only=True, data_only=True)
    for sheet in book.worksheets:
        found = find_header(list(sheet.iter_rows(min_row=1, max_row=10, values_only=True)))
        if not found:
            continue
        header_row, headers = found
        key_index = next((i for i, value in enumerate(headers) if str(value or "").strip().lower() in {"item_nbr", "item number", "item_number", "item", "upc", "upc_nbr"}), None)
        if key_index is None:
            continue
        for values in sheet.iter_rows(min_row=header_row + 2, values_only=True):
            if key(values[key_index] if key_index < len(values) else None) == "981057543":
                result.append({"file": path.name, "sheet": sheet.title, "headers": headers, "values": list(values), "vigente": is_current_history_row(headers, values, today=today)})
    book.close()
print(json.dumps(result, ensure_ascii=False, default=str))
