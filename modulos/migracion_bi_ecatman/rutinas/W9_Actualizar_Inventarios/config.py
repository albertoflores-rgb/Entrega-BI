"""Configuración portable de la rutina W9."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_FILE = ROOT / "config.json"


def load() -> dict:
    if not CONFIG_FILE.is_file():
        raise FileNotFoundError(
            f"Falta {CONFIG_FILE.name}. Copia config.example.json como config.json "
            "y ajusta base_dir a la ubicación de E-Catman en esta computadora."
        )
    with CONFIG_FILE.open(encoding="utf-8") as stream:
        config = json.load(stream)
    base_dir = Path(config["base_dir"]).expanduser()
    inventory_dir = base_dir / config.get("inventory_dir", "Inventarios")
    return {
        "base_dir": base_dir,
        "inventory_dir": inventory_dir,
        "dsv_dir": base_dir / config.get("dsv_dir", "DSV"),
        "external_links": {
            name: base_dir / name for name in config.get("external_links", [])
        },
        "task_name": config.get("schedule_task_name", "InventariosEcatman600AM"),
    }
