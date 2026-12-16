"""
setup_scheduler.py -- Registra la tarea SEMANAL en Windows Task Scheduler
para mantener mini_app v2 (historico_app_v2) al dia para compartir.
Ejecutar UNA VEZ (desde el venv de esta app):

    .venv\\Scripts\\python.exe setup_scheduler.py

La tarea se llama "MiniAppV2RefreshViernes10AM" y corre
refresh_and_package.py todos los VIERNES a las 10:00 AM -- pedido
explicito de Alberto, 10-sep-2026. Costo real de BigQuery aceptado
explicitamente: ~54 GB por corrida (~14.66 GB base + ~39 GB margen,
este ultimo con costo FIJO sin importar rango de fechas/categorias).

OJO (misma leccion aprendida documentada para W6): esta tarea usa
LogonType "InteractiveToken" (default, igual que las demas rutinas de
este repo) -- requiere una sesion de Windows iniciada a las 10am
(bloquear pantalla con Win+L esta bien, CERRAR SESION no). No se puede
cambiar a S4U sin permisos de administrador en esta maquina.
"""
from __future__ import annotations
import subprocess
import sys
import pathlib
import textwrap


TASK_NAME  = "MiniAppV2RefreshViernes10AM"
SCRIPT_DIR = pathlib.Path(__file__).parent.resolve()
MAIN_PY    = SCRIPT_DIR / "refresh_and_package.py"
PYTHON_EXE = pathlib.Path(sys.executable).resolve()
LOG_FILE   = SCRIPT_DIR / "refresh_and_package.log"


def create_task() -> None:
    """Crea (o actualiza) la tarea programada en Windows."""

    xml = textwrap.dedent(f"""\
    <?xml version="1.0" encoding="UTF-16"?>
    <Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
      <RegistrationInfo>
        <Description>Refresh semanal (viernes 10am) de mini_app v2 (historico_app_v2): repull de BigQuery (base + margen Netships/MUMD, 76 categorias) y reempaquetado del .zip para compartir. Costo real ~54 GB/corrida, aceptado explicitamente por Alberto 10-sep-2026.</Description>
      </RegistrationInfo>
      <Triggers>
        <CalendarTrigger>
          <StartBoundary>2026-09-11T10:00:00</StartBoundary>
          <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
          <Enabled>true</Enabled>
          <ScheduleByWeek>
            <DaysOfWeek>
              <Friday />
            </DaysOfWeek>
            <WeeksInterval>1</WeeksInterval>
          </ScheduleByWeek>
        </CalendarTrigger>
      </Triggers>
      <Settings>
        <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
        <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
        <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
        <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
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
        print(f"   Horario: todos los VIERNES a las 10:00 AM")
        print(f"   Limite de ejecucion: 2 horas")
        print(f"   Log:     {LOG_FILE}")
        print(f"   Costo BQ esperado por corrida: ~54 GB (14.66 GB base + 39 GB margen)")
        print(f"   IMPORTANTE: requiere sesion de Windows iniciada (pantalla bloqueada esta bien) y VPN Walmart/Eagle WiFi")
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
    parser = argparse.ArgumentParser(description="Gestionar tarea semanal de refresh de mini_app v2")
    parser.add_argument("action", choices=["install", "query", "delete", "run"],
                        nargs="?", default="install",
                        help="Accion a realizar (default: install)")
    args = parser.parse_args()

    if   args.action == "install": create_task()
    elif args.action == "query":   query_task()
    elif args.action == "delete":  delete_task()
    elif args.action == "run":     run_now()
