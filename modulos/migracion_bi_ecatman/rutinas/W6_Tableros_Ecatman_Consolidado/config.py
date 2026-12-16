"""
config.py -- Rutas y constantes de la rutina "Tableros Ecatman
Consolidado" (W6).
"""
from __future__ import annotations
import pathlib

ROUTINE_DIR = pathlib.Path(__file__).parent.resolve()

# Igual patron que W5: los tableros reales viven en catman_equipos/ y
# tablero_insights_com_<team>/, NO dentro de rutinas/. Esta rutina solo
# orquesta esos scripts con su propio venv dedicado (copiado de W5 --
# mismas dependencias exactas: pandas, google-cloud-bigquery, openpyxl,
# db-dtypes -- ver CHANGELOG.md).
WORKSPACE_DIR = (ROUTINE_DIR / ".." / "..").resolve()
CATMAN_DIR = WORKSPACE_DIR / "catman_equipos"
PIPELINE_DIR = CATMAN_DIR / "pipeline"

LOG_FILE = ROUTINE_DIR / "run.log"

# --------------------------------------------------------------
# Fase 3 (04-sep-2026) -- Abarrotes se orquesta DESDE ESTA MISMA
# rutina, pero su logica/queries SIGUEN siendo standalone (pipeline
# propio en tablero_insights_com_abarrotes/, PROYECTO BQ propio
# invocado por su propio codigo). Lo unico que cambia es QUIEN lo
# dispara -- ver README.md seccion "Abarrotes en W6" para el detalle
# completo de por que NO se fusiona con el pipeline generico.
#
# Abarrotes tiene su PROPIO venv (rutinas/W4_.../.venv), DISTINTO del
# venv de esta rutina (W6) -- nunca usar sys.executable para llamar su
# main.py, siempre el python.exe de SU venv.
ABARROTES_KEY = "abarrotes"
ABARROTES_HTML_DIR = "tablero_insights_com_abarrotes"
ABARROTES_ROUTINE_DIR = WORKSPACE_DIR / "rutinas" / "W4_Tablero_Insights_Com_Abarrotes"
ABARROTES_VENV_PYTHON = ABARROTES_ROUTINE_DIR / ".venv" / "Scripts" / "python.exe"
ABARROTES_MAIN = ABARROTES_ROUTINE_DIR / "main.py"
ABARROTES_ROUTINE_LOG = ABARROTES_ROUTINE_DIR / "run.log"

# Categorias de Abarrotes para el chequeo de integridad dedicado --
# MISMA lista que catman_equipos/teams_config.py::ABARROTES_CAT_NBRS
# (que a su vez la copio TAL CUAL del WHERE de
# query_item_total_abarrotes.sql). Se importa de teams_config en
# main.py (sys.path incluye CATMAN_DIR) en vez de declararla aqui de
# nuevo, para no tener una TERCERA copia del mismo numero magico.

# Los 6 equipos reales de E-Catman (igual que W5).
TEAMS = {
    "perecederos": "tablero_insights_com_perecederos",
    "impulso": "tablero_insights_com_impulso",
    "seasonal": "tablero_insights_com_seasonal",
    "apparel": "tablero_insights_com_apparel",
    "tecnologia": "tablero_insights_com_tecnologia",
    "salud_bienestar": "tablero_insights_com_salud_bienestar",
}

# El 7mo tablero -- vista consolidada de TODO el universo (6 equipos +
# Abarrotes + 5 categorias huerfanas). Ver catman_equipos/teams_config.py
# (EXTRA_TEAMS) y catman_equipos/build_total_departamentos.py.
TOTAL_DEPARTAMENTOS_KEY = "total_departamentos"
TOTAL_DEPARTAMENTOS_HTML_DIR = "tablero_insights_com_total_departamentos"

# --------------------------------------------------------------
# V1 LEGADO -- "Total Departamentos" ad-hoc (02-sep-2026), slug de
# Puppy Pages `tablero-total-departamentos` (SIN "-insights-com-").
# Agregado a esta rutina 04-sep-2026 con luz verde EXPLICITA de
# Alberto, quien confirmo entender el costo real (~2.7-3.9 TB POR
# CORRIDA, cada lunes -- el bloque de Impresiones Adobe sin filtro de
# categoria). Se corre como paso NO BLOQUEANTE y AL FINAL de todo lo
# demas (ver main.py): un fallo aqui (o el tope de seguridad de 5 TB
# de run_query.py) NUNCA debe tumbar los 8 tableros reales, que son
# los que de verdad importan dia a dia. Tiene su PROPIO venv, igual
# patron que Abarrotes.
V1_LEGACY_KEY = "total_departamentos_v1_legado"
V1_LEGACY_DIR = WORKSPACE_DIR / "tablero_total_departamentos_v1"
V1_LEGACY_VENV_PYTHON = V1_LEGACY_DIR / ".venv" / "Scripts" / "python.exe"
V1_LEGACY_PIPELINE = V1_LEGACY_DIR / "run_pipeline.py"

ALL_HTML_TEAMS = {
    ABARROTES_KEY: ABARROTES_HTML_DIR,
    **TEAMS,
    TOTAL_DEPARTAMENTOS_KEY: TOTAL_DEPARTAMENTOS_HTML_DIR,
}

# Orden de ejecucion Y de apertura al final -- Abarrotes primero (ver
# main.py para el razonamiento completo de por que este orden). El V1
# legado NO entra en ALL_HTML_TEAMS/EXECUTION_ORDER -- vive fuera de
# ese patron a proposito porque su HTML esta en otra carpeta
# (tablero_total_departamentos_v1/, no <html_name>/<html_name>.html) y
# porque es no-bloqueante/opcional (ver main.py).
# Total Departamentos se omite de las actualizaciones oficiales hasta nuevo aviso.
# No se genera, valida ni abre en la corrida diaria.
EXECUTION_ORDER = [ABARROTES_KEY] + list(TEAMS)


def html_path(team_key: str) -> pathlib.Path:
    html_name = ALL_HTML_TEAMS[team_key]
    return WORKSPACE_DIR / html_name / f"{html_name}.html"
