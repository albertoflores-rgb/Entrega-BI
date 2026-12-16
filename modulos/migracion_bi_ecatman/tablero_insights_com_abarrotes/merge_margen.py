"""Integra el margen compartido de historico_app_v2 al tablero Abarrotes."""
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.argv = [sys.argv[0], str(Path(__file__).resolve().parent),
            "--margin-csv", str(ROOT / "catman_equipos" / "raw_margen_inicial_sostenido_diario.csv")]
runpy.run_path(str(ROOT / "merge_margen_insights.py"), run_name="__main__")
