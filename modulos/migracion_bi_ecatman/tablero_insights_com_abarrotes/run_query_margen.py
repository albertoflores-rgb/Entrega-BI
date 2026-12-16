"""Reusa la corrida compartida de margen; evita pagarla dos veces en W6."""
from datetime import date
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / "catman_equipos" / "raw_margen_inicial_sostenido_diario.csv"
if out.exists() and date.fromtimestamp(out.stat().st_mtime) == date.today():
    print("CSV de margen compartido ya esta fresco; se reutiliza.")
else:
    runpy.run_path(str(ROOT / "catman_equipos" / "run_query_margen.py"), run_name="__main__")
