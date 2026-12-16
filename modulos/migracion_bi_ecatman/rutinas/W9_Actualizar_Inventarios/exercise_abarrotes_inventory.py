"""Genera una extracción única de inventario para Abarrotes."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

CATEGORIES = (41, 43, 46, 49, 53, 68)
BASE_DIR = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios")
DEFAULT_SOURCE = BASE_DIR / "Inventarios x Item.xlsx"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "Extraccion_Unica_Inventario_Abarrotes_20261104.xlsx"
SOURCE_SHEET = "Inventario Plano"


def category_number(value: object) -> int | None:
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None


def style_header(row: tuple[object, ...]) -> None:
    for cell in row:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if not args.source.is_file():
        raise FileNotFoundError(args.source)
    if args.output.resolve() == args.source.resolve():
        raise ValueError("La salida debe ser un archivo nuevo, distinto del inventario")

    source_book = load_workbook(args.source, read_only=True, data_only=True)
    source_sheet = source_book[SOURCE_SHEET]
    rows = source_sheet.iter_rows(values_only=True)
    headers = tuple(next(rows))
    category_index = headers.index("Cat_Nbr")
    item_index = headers.index("Item_Nbr")
    detail: list[tuple[object, ...]] = []
    by_category: Counter[int] = Counter()
    items_by_category: defaultdict[int, set[object]] = defaultdict(set)
    for row in rows:
        category = category_number(row[category_index])
        if category not in CATEGORIES:
            continue
        detail.append(tuple(row))
        by_category[category] += 1
        items_by_category[category].add(row[item_index])
    source_book.close()

    book = Workbook()
    summary = book.active
    summary.title = "Resumen"
    summary.append(("Extracción única — Inventario Abarrotes", None))
    summary.append(("Fuente", args.source.name))
    summary.append(("Hoja fuente", SOURCE_SHEET))
    summary.append(("Categorías", ", ".join(map(str, CATEGORIES))))
    summary.append(("Filas de inventario", len(detail)))
    summary.append(("Artículos únicos", len({row[item_index] for row in detail})))
    summary.append(())
    summary.append(("Categoría", "Filas de inventario", "Artículos únicos"))
    for category in CATEGORIES:
        summary.append((category, by_category[category], len(items_by_category[category])))
    style_header(summary[8])
    summary.freeze_panes = "A9"
    for column, width in {"A": 28, "B": 22, "C": 22}.items():
        summary.column_dimensions[column].width = width

    detail_sheet = book.create_sheet(SOURCE_SHEET)
    detail_sheet.append(headers)
    style_header(detail_sheet[1])
    for row in detail:
        detail_sheet.append(row)
    detail_sheet.freeze_panes = "A2"
    detail_sheet.auto_filter.ref = detail_sheet.dimensions

    methodology = book.create_sheet("Metodologia")
    methodology.append(("Campo", "Valor"))
    style_header(methodology[1])
    for row in (
        ("Fuente", str(args.source)),
        ("Hoja fuente", SOURCE_SHEET),
        ("Filtro", "Cat_Nbr IN (41, 43, 46, 49, 53, 68)"),
        ("Alcance", "Todo registro del inventario que pertenece a esas categorías"),
        ("Status", "No se excluyen registros por Status; el ejercicio conserva el portafolio completo"),
        ("Naturaleza", "Extracción única; no sustituye inventarios, EFI ni ninguna rutina"),
    ):
        methodology.append(row)
    methodology.column_dimensions["A"].width = 24
    methodology.column_dimensions["B"].width = 110

    args.output.parent.mkdir(parents=True, exist_ok=True)
    book.save(args.output)
    print(f"Fuente: {args.source}")
    print(f"Salida: {args.output}")
    print(f"Filas de inventario: {len(detail)}")
    print(f"Artículos únicos: {len({row[item_index] for row in detail})}")
    for category in CATEGORIES:
        print(f"CAT {category}: filas={by_category[category]} items={len(items_by_category[category])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
