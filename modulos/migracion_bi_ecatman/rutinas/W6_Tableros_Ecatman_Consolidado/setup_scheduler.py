"""
setup_scheduler.py — Registra la tarea en Windows Task Scheduler.
Ejecutar UNA VEZ (desde el venv de esta rutina):

    .venv\\Scripts\\python.exe setup_scheduler.py

La tarea se llama "TablerosEcatmanConsolidado700AM" y ejecuta main.py
todos los dias a las 07:00 AM (mismo horario en el que arrancaba W5
-- Abarrotes ahora corre PRIMERO como paso 0 dentro de este mismo
main.py, seguido de los 6 equipos y Total Departamentos; ver
README.md para el detalle completo del flujo).

Esta tarea REEMPLAZA a las dos tareas viejas:
  - TableroInsightsComAbarrotes830AM (W4, Abarrotes solo)
  - TablerosEquiposEcatman700AM      (W5, 6 equipos solo)
Ambas deben quedar DESHABILITADAS (no borradas) una vez que esta tarea
nueva se registre y se valide -- ver README.md seccion "Promover a
produccion" para el detalle de por que no se borran (rollback).
"""
from __future__ import annotations
import subprocess
import sys
import pathlib
import textwrap


TASK_NAME  = "TablerosEcatmanConsolidado700AM"
SCRIPT_DIR = pathlib.Path(__file__).parent.resolve()
MAIN_PY    = SCRIPT_DIR / "main.py"
PYTHON_EXE = pathlib.Path(sys.executable).resolve()
LOG_FILE   = SCRIPT_DIR / "run.log"


def create_task() -> None:
    """Crea (o actualiza) la tarea programada en Windows."""

    xml = textwrap.dedent(f"""\
    <?xml version="1.0" encoding="UTF-16"?>
    <Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
      <RegistrationInfo>
        <Description>Actualiza y abre los 8 Tableros Insights .com de E-Catman (Abarrotes + Perecederos/Impulso/Seasonal/Apparel/Tecnologia/Salud y Bienestar + Total Departamentos) en una sola corrida consolidada. Reemplaza a TableroInsightsComAbarrotes830AM y TablerosEquiposEcatman700AM.</Description>
      </RegistrationInfo>
      <Triggers>
        <CalendarTrigger>
          <StartBoundary>2026-09-05T07:00:00</StartBoundary>
          <ExecutionTimeLimit>PT1H</ExecutionTimeLimit>
          <Enabled>true</Enabled>
          <ScheduleByDay>
            <DaysInterval>1</DaysInterval>
          </ScheduleByDay>
        </CalendarTrigger>
      </Triggers>
      <Settings>
        <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
        <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
        <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
        <ExecutionTimeLimit>PT1H</ExecutionTimeLimit>
        <Priority>7</Priority>
        <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
      </Settings>
      <Actions Context="Author">
        <Exec>
          <Command>{PYTHON_EXE}</Command>
          <Arguments>"{MAIN_PY}"</Arguments>
          <WorkingDirectory>{SCRIPT_DIR}</WorkingDirectory>
        </Exec>
      </Actions>
    </Task>
    """)

    xml_path = SCRIPT_DIR / "_task.xml"
    xml_path.write_text(xml, encoding="utf-16")

    result = subprocess.run(
        ["schtasks", "/Create", "/TN", TASK_NAME,
         "/XML", str(xml_path), "/F"],
        capture_output=True, text=True
    )

    xml_path.unlink(missing_ok=True)

    if result.returncode == 0:
        print(f"[OK] Tarea '{TASK_NAME}' registrada correctamente.")
        print(f"   Ejecuta: {PYTHON_EXE} {MAIN_PY}")
        print(f"   Horario: todos los dias a las 07:00 AM")
        print(f"   Log:     {LOG_FILE}")
        print(f"   Nota:    Abarrotes corre como paso 0 dentro de main.py, con SU")
        print(f"            PROPIO venv (W4/.venv) -- no usa {PYTHON_EXE} para ese paso.")
    else:
        print(f"[ERROR] Error al registrar la tarea:")
        print(result.stderr or result.stdout)
        sys.exit(1)


def query_task() -> None:
    r = subprocess.run(
        ["schtasks", "/Query", "/TN", TASK_NAME, "/FO", "LIST"],
        capture_output=True, text=True
    )
    print(r.stdout if r.returncode == 0 else "Tarea no encontrada.")


def delete_task() -> None:
    r = subprocess.run(
        ["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
        capture_output=True, text=True
    )
    print("Tarea eliminada." if r.returncode == 0 else r.stderr)


def run_now() -> None:
    r = subprocess.run(
        ["schtasks", "/Run", "/TN", TASK_NAME],
        capture_output=True, text=True
    )
    print("Tarea ejecutada." if r.returncode == 0 else r.stderr)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Gestionar tarea de los 8 Tableros Ecatman Consolidado (W6)")
    parser.add_argument("action", choices=["install", "query", "delete", "run"],
                         nargs="?", default="install",
                         help="Accion a realizar (default: install)")
    args = parser.parse_args()

    if   args.action == "install": create_task()
    elif args.action == "query":   query_task()
    elif args.action == "delete":  delete_task()
    elif args.action == "run":     run_now()
