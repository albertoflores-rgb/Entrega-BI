"""Instala la actualización semanal de la mini app de Histórico."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TASK_NAME = "HistoricoMiniAppLunes0000"
ROUTINE = Path(__file__).resolve().parent
RUNNER = ROUTINE / "run_refresh.bat"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")


def install() -> int:
    command = [
        "schtasks", "/Create", "/TN", TASK_NAME,
        "/TR", f'"{RUNNER}"',
        "/SC", "WEEKLY", "/D", "MON", "/ST", "12:00", "/F",
    ]
    result = run(*command)
    print(result.stdout or result.stderr)
    return result.returncode


def query() -> int:
    result = run("schtasks", "/Query", "/TN", TASK_NAME, "/FO", "LIST", "/V")
    print(result.stdout or result.stderr)
    return result.returncode


def delete() -> int:
    result = run("schtasks", "/Delete", "/TN", TASK_NAME, "/F")
    print(result.stdout or result.stderr)
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "query", "delete"], nargs="?", default="query")
    args = parser.parse_args()
    return {"install": install, "query": query, "delete": delete}[args.action]()


if __name__ == "__main__":
    raise SystemExit(main())
