"""
main.py -- Script principal de la rutina consolidada "Tableros Ecatman
Consolidado" (W6) -- TODAVIA NO esta en Task Scheduler, se corre a
mano mientras se valida de punta a punta.

Cuando se promueva a produccion, esta rutina REEMPLAZARIA tanto a W5
(TablerosEquiposEcatman700AM, 6 equipos) como a W4
(TableroInsightsComAbarrotes830AM, Abarrotes) -- ver seccion
"Promover a produccion" en README.md para el checklist pendiente.

Flujo (8 tableros: Abarrotes + 6 equipos + Total Departamentos):

  0. ABARROTES (paso nuevo, 04-sep-2026) -- corre el pipeline COMPLETO
     y standalone de Abarrotes (rutinas/W4_Tablero_Insights_Com_Abarrotes/
     main.py: run_query.py -> build_merge.py -> match_site.py ->
     finalize_data.py -> finalize_explorer.py -> finalize_promos.py ->
     finalize_sept.py -> build_dashboard.py), invocado con SU PROPIO
     venv (rutinas/W4_.../.venv/Scripts/python.exe) -- nunca el venv de
     esta rutina. Va PRIMERO porque:
       (a) es el pipeline mas largo/rico (8 pasos, incluye Excel de
           OneDrive, cruce de promos y explorador BQ) -- si algo va a
           fallar, mejor enterarse temprano en la corrida;
       (b) confirmado por codigo (no solo por lo documentado antes):
           tanto Abarrotes (tablero_insights_com_abarrotes/run_query.py)
           como el query combinado de los 6 equipos/Total Departamentos
           (catman_equipos/run_query_combined.py) usan HOY el MISMO
           proyecto BQ ("wmt-intl-cons-mx-users") -- por eso esta
           rutina los corre SECUENCIALES, nunca en paralelo, para no
           competir por cuota/slots del mismo proyecto (el mismo motivo
           por el que W5 y W4 estaban escalonados 7:00/8:30 en
           produccion). Si esto llega a diferir en el futuro, revisar
           antes de paralelizar.
     Su logica/queries/venv/proyecto BQ NO se tocan ni se fusionan con
     el pipeline generico -- solo cambia QUIEN lo dispara.

  1. UNA sola consulta a BigQuery para el universo COMPLETO de
     categorias (6 equipos + Abarrotes + 5 huerfanas -- ver
     teams_config.all_cat_nbrs_universe()) via run_query_combined.py.
     Costo real: ~18-19GB, IGUAL que pedir solo 66 categorias
     (confirmado con dry_run, ver teams_config.py).
  2. Separa el CSV combinado por equipo + total_departamentos,
     localmente, sin costo BQ adicional (split_by_team.py).
  3. Chequeo de integridad NO BLOQUEANTE (x2): venta .com de ayer vs
     promedio de los ultimos 7 dias, para (a) el universo de los 6
     equipos + huerfanas (ya existia) y (b) Abarrotes especificamente
     (nuevo, mismo script generico con --cats). Si hay alerta, se
     imprime y se loguea, pero el pipeline SIGUE.
  4. Corre el pipeline completo de los 6 equipos
     (run_team_pipeline.py --all) + el pipeline de Total Departamentos
     (build_total_departamentos.py).
  5. Si todo termina bien, abre los 8 HTML resultantes en el navegador
     (Abarrotes primero, luego los 6 equipos, luego Total Departamentos).
  6. Registra cada paso en run.log (el de ESTA rutina). El run.log
     PROPIO de Abarrotes (rutinas/W4_.../run.log) tambien se sigue
     generando normal, como si se hubiera corrido standalone -- ver
     README.md para donde revisar cada uno. Si un paso CRITICO falla
     (no los chequeos de integridad, que nunca cuentan como fallo), se
     detiene ahi.

Publicar en Puppy Pages sigue siendo manual: pidele a Tyzon "publica
los 8 tableros de E-Catman" cuando quieras compartir la version del dia.
"""
from __future__ import annotations
import logging
import os
import pathlib
import subprocess
import sys
from datetime import datetime

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

SCRIPT_DIR = pathlib.Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

from config import (
    CATMAN_DIR, PIPELINE_DIR, TEAMS, TOTAL_DEPARTAMENTOS_KEY, LOG_FILE, html_path,
    ABARROTES_KEY, ABARROTES_ROUTINE_DIR, ABARROTES_VENV_PYTHON, ABARROTES_MAIN,
    ABARROTES_ROUTINE_LOG, EXECUTION_ORDER,
    V1_LEGACY_VENV_PYTHON, V1_LEGACY_PIPELINE, V1_LEGACY_DIR,
)

# teams_config.py vive en CATMAN_DIR, no en SCRIPT_DIR -- se agrega
# aparte para poder importar ABARROTES_CAT_NBRS sin duplicarla de nuevo.
sys.path.insert(0, str(CATMAN_DIR))
from teams_config import ABARROTES_CAT_NBRS  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(open(sys.stdout.fileno(), mode='w', encoding='utf-8', closefd=False)),
    ],
)
log = logging.getLogger(__name__)


def _open(path: pathlib.Path) -> None:
    if sys.platform == "win32":
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)])
    else:
        subprocess.run(["xdg-open", str(path)])


def run_script(script_path: pathlib.Path, args: list[str], cwd: pathlib.Path,
               python_exe: str | pathlib.Path | None = None, tag: str = "") -> bool:
    """Corre un script con un interprete dado (por defecto el de ESTA
    rutina, sys.executable -- pero para Abarrotes SIEMPRE se pasa
    explicitamente su propio venv, nunca el de W6)."""
    exe = str(python_exe) if python_exe else sys.executable
    prefix = f"[{tag}] " if tag else ""
    log.info("--- %s%s %s (%s) ---", prefix, script_path.name, " ".join(args), exe)
    result = subprocess.run(
        [exe, str(script_path), *args],
        cwd=str(cwd),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.stdout:
        for line in result.stdout.strip().splitlines():
            log.info("    %s%s", prefix, line)
    if result.returncode != 0:
        log.error("[FALLO] %s%s (exit code %s)", prefix, script_path.name, result.returncode)
        if result.stderr:
            for line in result.stderr.strip().splitlines():
                log.error("    %s%s", prefix, line)
        return False
    return True


def run_script_nonblocking(script_path: pathlib.Path, args: list[str], cwd: pathlib.Path,
                            python_exe: str | pathlib.Path | None = None, tag: str = "") -> None:
    """Como run_script, pero un fallo aqui SOLO se loguea como AVISO --
    nunca detiene el pipeline. Usado para validate_integrity.py (que
    por diseno es informativo, no un gate de calidad duro) y para el
    pipeline V1 legado de Total Departamentos (que SI puede fallar de
    verdad -- tope de seguridad BQ, cuota, etc. -- pero nunca debe
    tumbar los 8 tableros reales)."""
    exe = str(python_exe) if python_exe else sys.executable
    prefix = f"[{tag}] " if tag else ""
    log.info("--- %s%s %s (no bloqueante, %s) ---", prefix, script_path.name, " ".join(args), exe)
    result = subprocess.run(
        [exe, str(script_path), *args],
        cwd=str(cwd),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.stdout:
        for line in result.stdout.strip().splitlines():
            log.info("    %s%s", prefix, line)
    if result.returncode != 0:
        log.warning("[AVISO -- no bloqueante] %s%s termino con exit code %s (se ignora, el pipeline continua)",
                    prefix, script_path.name, result.returncode)
        if result.stderr:
            for line in result.stderr.strip().splitlines():
                log.warning("    %s%s", prefix, line)


def main() -> None:
    log.info("=" * 60)
    log.info("Iniciando actualizacion CONSOLIDADA de los 7 Tableros oficiales "
              "(W6, Abarrotes + 6 equipos; Total Departamentos omitido): %s",
              datetime.now().strftime("%d/%m/%Y %H:%M:%S"))

    # 0.1 Margen compartido -- mismo query de historico_app_v2 para los
    # ocho tableros. Debe correr antes de Abarrotes porque su merge lo lee.
    if not run_script(CATMAN_DIR / "run_query_margen.py", [], CATMAN_DIR):
        log.error("Pipeline detenido en run_query_margen.py")
        sys.exit(1)

    # 0. ABARROTES -- pipeline propio, venv propio, proyecto BQ propio
    # a nivel de codigo (aunque hoy coincide con el de los 6 equipos --
    # ver docstring arriba). Se invoca su main.py TAL CUAL, sin
    # reescribir/duplicar sus 8 pasos internos.
    if not ABARROTES_VENV_PYTHON.exists():
        log.error("[FALLO] No se encontro el venv dedicado de Abarrotes en %s -- "
                   "revisa rutinas/W4_Tablero_Insights_Com_Abarrotes/.venv", ABARROTES_VENV_PYTHON)
        sys.exit(1)
    if not run_script(ABARROTES_MAIN, [], ABARROTES_ROUTINE_DIR,
                       python_exe=ABARROTES_VENV_PYTHON, tag="Abarrotes"):
        log.error("Pipeline detenido en Abarrotes (main.py) -- ver detalle arriba y en %s", ABARROTES_ROUTINE_LOG)
        sys.exit(1)

    # 1-2. Query combinado (universo completo) + split por equipo/total (viven en catman_equipos/)
    if not run_script(CATMAN_DIR / "run_query_combined.py", [], CATMAN_DIR):
        log.error("Pipeline detenido en run_query_combined.py")
        sys.exit(1)
    if not run_script(CATMAN_DIR / "split_by_team.py", [], CATMAN_DIR):
        log.error("Pipeline detenido en split_by_team.py")
        sys.exit(1)

    # 2b. Los cortes de noviembre se calculan en el query consolidado W6.
    # El query standalone histórico de Abarrotes no los traía; se reutiliza
    # el CSV consolidado por Item_Nbr y se reconstruyen solo los pasos
    # downstream de Abarrotes, sin pagar un segundo escaneo de BQ.
    if not run_script(
        ABARROTES_ROUTINE_DIR.parent.parent / "tablero_insights_com_abarrotes" / "merge_october_metrics.py",
        [],
        ABARROTES_ROUTINE_DIR.parent.parent / "tablero_insights_com_abarrotes",
        python_exe=ABARROTES_VENV_PYTHON,
        tag="Abarrotes-Noviembre",
    ):
        log.error("Pipeline detenido al integrar cortes de noviembre en Abarrotes")
        sys.exit(1)
    for downstream_step in ("build_merge.py", "merge_adobe.py", "merge_margen.py", "match_site.py", "finalize_data.py",
                            "finalize_explorer.py", "finalize_promos.py",
                            "finalize_sept.py", "build_dashboard.py"):
        if not run_script(
            ABARROTES_ROUTINE_DIR.parent.parent / "tablero_insights_com_abarrotes" / downstream_step,
            [],
            ABARROTES_ROUTINE_DIR.parent.parent / "tablero_insights_com_abarrotes",
            python_exe=ABARROTES_VENV_PYTHON,
            tag=f"Abarrotes-Noviembre/{downstream_step}",
        ):
            log.error("Pipeline detenido en refresco noviembre de Abarrotes: %s", downstream_step)
            sys.exit(1)

    # 3a. Chequeo de integridad -- universo 6 equipos + huerfanas (NO bloqueante).
    run_script_nonblocking(CATMAN_DIR / "validate_integrity.py", [], CATMAN_DIR)

    # 3b. Chequeo de integridad -- Abarrotes especificamente (nuevo, mismo
    # script generico con --cats, MISMA logica venta-ayer-vs-promedio-7d,
    # NO bloqueante). Usa las categorias de teams_config.ABARROTES_CAT_NBRS
    # para no volver a hardcodear la lista una tercera vez.
    cats_arg = ",".join(str(c) for c in ABARROTES_CAT_NBRS)
    run_script_nonblocking(
        CATMAN_DIR / "validate_integrity.py",
        ["--cats", cats_arg],
        CATMAN_DIR,
        tag="Abarrotes",
    )

    # 4a. Pipeline completo de los 6 equipos
    if not run_script(PIPELINE_DIR / "run_team_pipeline.py", ["--all"], PIPELINE_DIR):
        log.error("Pipeline detenido en run_team_pipeline.py --all")
        sys.exit(1)

    # 4b. Total Departamentos omitido por decisión operativa.
    # No se genera ni se valida en la actualización diaria; su HTML previo
    # permanece intacto para consulta histórica/manual.
    log.info("[Omitido] Total Departamentos excluido de la corrida oficial.")

    # 5. Gate final de publicación: ningún dashboard queda listo si
    # noviembre viene vacío, sin LY, sin subcategorías o sin items.
    if not run_script(SCRIPT_DIR / "validate_dashboard_outputs.py", [], SCRIPT_DIR):
        log.error("[GATE BLOQUEADO] No se abren ni se consideran publicables los dashboards.")
        sys.exit(1)

    log.info("-" * 60)
    log.info("[OK] Pipeline completo (7 tableros oficiales: Abarrotes + 6 equipos). Abriendo los HTML...")

    for team_key in EXECUTION_ORDER:
        html = html_path(team_key)
        if html.exists():
            _open(html)
            log.info("[OK] Abierto: %s", html)
        else:
            log.error("[FALLO] No se encontro el HTML de %s en %s", team_key, html)

    log.info("Recuerda: publicar en Puppy Pages sigue siendo manual (pidele a Tyzon).")
    log.info("Log detallado de Abarrotes (ademas de este run.log): %s", ABARROTES_ROUTINE_LOG)
    log.info("Esta rutina (W6) TODAVIA NO esta en Task Scheduler -- ver README.md, seccion 'Promover a produccion'.")

    # 9. V1 LEGADO -- "Total Departamentos" ad-hoc, slug de Puppy Pages
    # `tablero-total-departamentos`. SOLO LOS LUNES: el CSV descargable
    # se refresca en la rutina semanal, no en cada corrida diaria de W6.
    # NO BLOQUEANTE y al final de todo lo demas: cuesta ~2.7-3.9 TB por
    # corrida (bloque de Impresiones Adobe sin filtro de categoria) y es
    # un tablero legado -- si algo falla aqui, los 8 tableros reales de
    # arriba YA quedaron listos y publicables.
    log.info("-" * 60)
    if datetime.now().weekday() != 0:
        log.info("[V1 legado] Omitido: este paso solo corre los lunes.")
        return

    log.info("[V1 legado] Lunes detectado; corriendo pipeline V1 (no bloqueante, ~2.7-3.9 TB)...")
    if not V1_LEGACY_VENV_PYTHON.exists():
        log.warning("[AVISO -- no bloqueante] No se encontro el venv del V1 legado en %s -- se omite este paso.", V1_LEGACY_VENV_PYTHON)
    else:
        run_script_nonblocking(
            V1_LEGACY_PIPELINE, [], V1_LEGACY_DIR,
            python_exe=V1_LEGACY_VENV_PYTHON, tag="V1-legado",
        )
        v1_html = V1_LEGACY_DIR / "current_live.html"
        if v1_html.exists():
            _open(v1_html)
            log.info("[OK] Abierto: %s", v1_html)

    log.info("=" * 60)


if __name__ == "__main__":
    main()
