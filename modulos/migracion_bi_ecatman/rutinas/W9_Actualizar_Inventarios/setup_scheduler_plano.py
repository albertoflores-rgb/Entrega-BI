"""Instala la tarea diaria del snapshot plano EFI a las 06:00."""
from __future__ import annotations

import pathlib
import subprocess
import sys
import textwrap

TASK_NAME = "InventarioPlanoInsights0600AM"
SCRIPT_DIR = pathlib.Path(__file__).parent.resolve()
PYTHON_EXE = pathlib.Path(sys.executable).resolve()
MAIN_PY = SCRIPT_DIR / "run_daily_inventario_plano.py"


def install() -> None:
    xml = textwrap.dedent(f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Genera el snapshot plano EFI mensualizado de inventarios</Description></RegistrationInfo>
  <Triggers><CalendarTrigger>
    <StartBoundary>2026-11-05T06:00:00</StartBoundary><Enabled>true</Enabled>
    <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
  </CalendarTrigger></Triggers>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT35M</ExecutionTimeLimit>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
  </Settings>
  <Actions Context="Author"><Exec>
    <Command>{PYTHON_EXE}</Command><Arguments>"{MAIN_PY}"</Arguments>
    <WorkingDirectory>{SCRIPT_DIR}</WorkingDirectory>
  </Exec></Actions>
</Task>''')
    xml_path = SCRIPT_DIR / "_task_plano.xml"
    xml_path.write_text(xml, encoding="utf-16")
    try:
        result = subprocess.run(
            ["schtasks", "/Create", "/TN", TASK_NAME, "/XML", str(xml_path), "/F"],
            text=True, capture_output=True,
        )
    finally:
        xml_path.unlink(missing_ok=True)
    if result.returncode:
        raise SystemExit(result.stderr or result.stdout)
    print(f"[OK] {TASK_NAME} instalada: diario 06:00 AM")


def query() -> None:
    result = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME, "/FO", "LIST"], text=True, capture_output=True)
    print(result.stdout if result.returncode == 0 else result.stderr)


def run_now() -> None:
    result = subprocess.run(["schtasks", "/Run", "/TN", TASK_NAME], text=True, capture_output=True)
    print(result.stdout if result.returncode == 0 else result.stderr)


def delete() -> None:
    result = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], text=True, capture_output=True)
    print(result.stdout if result.returncode == 0 else result.stderr)


if __name__ == "__main__":
    actions = {"install": install, "query": query, "run": run_now, "delete": delete}
    action = sys.argv[1] if len(sys.argv) > 1 else "install"
    if action not in actions:
        raise SystemExit("Uso: setup_scheduler_plano.py [install|query|run|delete]")
    actions[action]()
