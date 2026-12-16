"""Gate de integridad para los 8 dashboards de W6.

La rutina no publica automáticamente, pero este gate impide marcar una
corrida como lista si la pestaña de diciembre llega vacía o sin datos mínimos.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DASHBOARDS = {
    "abarrotes": ("tablero_insights_com_abarrotes", "oct_data.json"),
    "perecederos": ("tablero_insights_com_perecederos", "oct_data.json"),
    "impulso": ("tablero_insights_com_impulso", "oct_data.json"),
    "seasonal": ("tablero_insights_com_seasonal", "oct_data.json"),
    "apparel": ("tablero_insights_com_apparel", "oct_data.json"),
    "tecnologia": ("tablero_insights_com_tecnologia", "oct_data.json"),
    "salud_bienestar": ("tablero_insights_com_salud_bienestar", "oct_data.json"),
}


def validate_dashboard(name: str, directory: str, data_file: str) -> list[str]:
    errors: list[str] = []
    out_dir = ROOT / directory
    html_path = out_dir / f"{directory}.html"
    data_path = out_dir / data_file
    if not html_path.is_file() or html_path.stat().st_size < 10_000:
        errors.append("HTML inexistente o sospechosamente pequeño")
    if not data_path.is_file():
        return errors + [f"falta {data_file}"]

    data = json.loads(data_path.read_text(encoding="utf-8"))
    if data.get("disponible") is False:
        errors.append(f"datos no disponibles: {data.get('motivo', 'sin motivo')}")
    all_data = data.get("todos", {})
    categories = all_data.get("categorias", [])
    events = all_data.get("eventos_diciembre", [])
    kpis = all_data.get("kpis", {})
    if not categories:
        errors.append("FCST sin categorías")
    if not isinstance(kpis.get("fcst_total"), (int, float)) or kpis["fcst_total"] <= 0:
        errors.append("FCST total vacío o no positivo")
    if len(events) != 1:
        errors.append(f"se esperaba el acumulado de diciembre y hay {len(events)} eventos")
    if events and not any(
        (float(event.get("venta_ty") or 0) + float(event.get("venta_ly") or 0)) > 0
        for event in events
    ):
        errors.append("acumulado diciembre sin TY ni LY")
    subcategories = sum(len(event.get("categorias", [])) for event in events)
    representative_items = sum(
        len(subcategory.get("items", []))
        for event in events
        for subcategory in event.get("categorias", [])
    )
    if subcategories == 0:
        errors.append("desglose por subcategoría vacío")
    if representative_items == 0:
        errors.append("items representativos ausentes")

    if html_path.is_file():
        html = html_path.read_text(encoding="utf-8", errors="replace")
        markers = ("Diciembre 2026", "december-events", "december-fcst")
        if name != "abarrotes":
            markers += ("Promociones Vigentes",)
        for marker in markers:
            if marker not in html:
                errors.append(f"HTML sin marcador {marker}")
    print(
        f"[{name}] {'OK' if not errors else 'FALLO'} | "
        f"categorías={len(categories)} subcategorías={subcategories} "
        f"items_representativos={representative_items}"
    )
    return errors


def main() -> None:
    failures = {
        name: validate_dashboard(name, directory, data_file)
        for name, (directory, data_file) in DASHBOARDS.items()
    }
    failures = {name: errors for name, errors in failures.items() if errors}
    if failures:
        print("[GATE BLOQUEADO] La corrida no queda lista para publicar:")
        for name, errors in failures.items():
            for error in errors:
                print(f"  - {name}: {error}")
        raise SystemExit(1)
    print("[GATE OK] Los 7 dashboards oficiales tienen FCST de diciembre y desglose completo; Total Departamentos fue omitido.")


if __name__ == "__main__":
    main()
