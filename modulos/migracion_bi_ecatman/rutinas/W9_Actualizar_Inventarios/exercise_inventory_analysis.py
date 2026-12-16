"""Calcula un ejercicio de inventario sobre el universo Abarrotes."""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

SOURCE = Path(__file__).resolve().parent / "Extraccion_Unica_Inventario_Abarrotes_20261104.xlsx"
OUTPUT = Path(__file__).resolve().parent / "Ejercicio_Inventario_Abarrotes_20261104.xlsx"
DETAIL_SHEET = "Inventario Plano"


def number(value: object) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def header_style(row: tuple[object, ...]) -> None:
    for cell in row:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")


def main() -> int:
    source_book = load_workbook(SOURCE, read_only=True, data_only=True)
    source = source_book[DETAIL_SHEET]
    iterator = source.iter_rows(values_only=True)
    headers = list(next(iterator))
    index = {str(name): position for position, name in enumerate(headers) if name}
    derived = [
        "Inventario_Total_Calculado", "Valor_Inventario_Costo", "Estado_Inventario",
    ]
    output_headers = headers + derived
    rows: list[tuple[object, ...]] = []
    by_category: defaultdict[object, dict[str, float]] = defaultdict(lambda: {
        "rows": 0, "items": 0, "inventory": 0, "orders": 0, "value": 0,
        "with_inventory": 0, "without_inventory": 0,
    })
    states: Counter[str] = Counter()
    items: set[object] = set()
    for raw in iterator:
        row = list(raw)
        category = row[index["Cat_Nbr"]]
        total = number(row[index["OHQty_Clubes"]]) + number(row[index["Inventario DSV"]])
        cost_value = total * number(row[index["Costo_Unit"]])
        orders = number(row[index["OO_En_Orden"]])
        state = "CON_INVENTARIO" if total > 0 else ("SOLO_EN_ORDEN" if orders > 0 else "SIN_INVENTARIO")
        rows.append(tuple(row) + (total, cost_value, state))
        stats = by_category[category]
        stats["rows"] += 1
        stats["inventory"] += total
        stats["orders"] += orders
        stats["value"] += cost_value
        stats["with_inventory"] += total > 0
        stats["without_inventory"] += total <= 0
        items.add(row[index["Item_Nbr"]])
        states[state] += 1
    source_book.close()

    book = Workbook()
    summary = book.active
    summary.title = "Resumen"
    summary.append(("Ejercicio de inventario — Abarrotes", None))
    summary.append(("Fuente", str(SOURCE)))
    summary.append(("Universo", "Categorías 41, 43, 46, 49, 53 y 68"))
    summary.append(("Artículos únicos", len(items)))
    summary.append(("Filas analizadas", len(rows)))
    summary.append(())
    summary.append(("Estado de inventario", "Artículos"))
    for state in ("CON_INVENTARIO", "SOLO_EN_ORDEN", "SIN_INVENTARIO"):
        summary.append((state, states[state]))
    summary.append(())
    summary.append(("Categoría", "Filas", "Inventario total", "En orden", "Valor a costo", "Con inventario", "Sin inventario"))
    for category in sorted(by_category, key=lambda value: str(value)):
        stats = by_category[category]
        summary.append((category, stats["rows"], stats["inventory"], stats["orders"], stats["value"], stats["with_inventory"], stats["without_inventory"]))
    header_style(summary[7])
    header_style(summary[12])
    summary.freeze_panes = "A8"

    detail = book.create_sheet(DETAIL_SHEET)
    detail.append(tuple(output_headers))
    header_style(detail[1])
    for row in rows:
        detail.append(row)
    detail.freeze_panes = "A2"
    detail.auto_filter.ref = detail.dimensions

    methodology = book.create_sheet("Metodologia")
    methodology.append(("Campo", "Definición"))
    header_style(methodology[1])
    for row in (
        ("Universo", "Los 5,907 registros de la extracción única de inventario de Abarrotes"),
        ("Inventario_Total_Calculado", "OHQty_Clubes + Inventario DSV"),
        ("Valor_Inventario_Costo", "Inventario_Total_Calculado × Costo_Unit"),
        ("CON_INVENTARIO", "Inventario total calculado mayor que cero"),
        ("SOLO_EN_ORDEN", "Inventario total cero y OO_En_Orden mayor que cero"),
        ("SIN_INVENTARIO", "Inventario total y órdenes en cero"),
        ("Limitación", "No incorpora ventas, demanda, cobertura ni disponibilidad EFI; es un ejercicio de inventario"),
        ("Naturaleza", "Extracción única; no sustituye fuentes ni rutinas operativas"),
    ):
        methodology.append(row)
    methodology.column_dimensions["A"].width = 32
    methodology.column_dimensions["B"].width = 115

    book.save(OUTPUT)
    print(f"Salida: {OUTPUT}")
    print(f"Artículos: {len(items)} | Filas: {len(rows)}")
    for state in ("CON_INVENTARIO", "SOLO_EN_ORDEN", "SIN_INVENTARIO"):
        print(f"{state}: {states[state]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
