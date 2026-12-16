"""Genera formato EFI usando inventario como única fuente de datos."""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = Path(__file__).resolve().parent / "Extraccion_Unica_Inventario_Abarrotes_20261104.xlsx"
EFI_TEMPLATE = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\EFI\Seguimiento Disponibilidad_20261104.xlsx")
OUTPUT = Path(__file__).resolve().parent / "Ejercicio_Inventario_Abarrotes_Formato_EFI_20261104.xlsx"
PRICE_HISTORY = ROOT / "rutinas" / "historico_precios" / "resumen_precios_2026-11-03.csv"
ACTIVE_CLUB_UNIVERSE = 189


def num(value: object) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def load_price_history() -> dict[str, dict[str, str]]:
    with PRICE_HISTORY.open(encoding="utf-8-sig", newline="") as stream:
        return {str(row["item"]).strip(): row for row in csv.DictReader(stream)}


def style_header(row: tuple[object, ...]) -> None:
    for cell in row:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")


def main() -> int:
    inventory_book = load_workbook(INVENTORY, read_only=True, data_only=True)
    inventory_sheet = inventory_book["Inventario Plano"]
    inventory_rows = inventory_sheet.iter_rows(values_only=True)
    inventory_headers = list(next(inventory_rows))
    inventory_index = {str(value): index for index, value in enumerate(inventory_headers) if value}
    source_rows = [list(row) for row in inventory_rows]
    inventory_book.close()

    template_book = load_workbook(EFI_TEMPLATE, read_only=True, data_only=True)
    efi_headers = list(next(template_book["integrado_Hero Items"].iter_rows(min_row=2, max_row=2, values_only=True)))
    template_book.close()
    efi_index = {str(value): index for index, value in enumerate(efi_headers) if value}
    price_history = load_price_history()
    history_headers = (
        "Fecha_Efectiva_Apuesta", "Historico_Primer_Fecha", "Historico_Primer_Precio",
        "Historico_Ultima_Fecha", "Historico_Ultimo_Precio", "Historico_Variacion_MXN",
        "Historico_Variacion_Pct", "Historico_Ultima_Fuente",
        "Tiendas_Activas_Inventario", "OOS_Inventario_Count", "OOS_Inventario_Rate",
    )

    def get(row: list[object], name: str) -> object:
        return row[inventory_index[name]]

    detail: list[tuple[object, ...]] = []
    states: Counter[str] = Counter()
    history_matches = 0
    for row in source_rows:
        club_inventory = num(get(row, "OHQty_Clubes"))
        dsv_inventory = num(get(row, "Inventario DSV"))
        fc_mx = num(get(row, "OHQty_FC_MX"))
        fc_mty = num(get(row, "OHQty_FC_MTY"))
        total = club_inventory + dsv_inventory + fc_mx + fc_mty
        orders = num(get(row, "OO_En_Orden"))
        active_stores = num(get(row, "Club_con_Inventario"))
        oos_count = max(ACTIVE_CLUB_UNIVERSE - active_stores, 0)
        oos_rate = oos_count / ACTIVE_CLUB_UNIVERSE
        state = "CON_INVENTARIO" if total > 0 else ("SOLO_EN_ORDEN" if orders > 0 else "SIN_INVENTARIO")
        states[state] += 1
        item_key = str(get(row, "Item_Nbr")).strip().split(".")[0]
        history = price_history.get(item_key)
        history_matches += bool(history)
        values = [None] * len(efi_headers)
        mapping = {
            "Item number": get(row, "Item_Nbr"), "descripcion": get(row, "Item_Desc_1"),
            "categoria": get(row, "Cat_Nbr"), "Cat_Desc": get(row, "Cat_Desc"),
            "Sub_Cat_Nbr": get(row, "Sub_Cat_Nbr"), "Sub_Cat_Desc": get(row, "Sub_Cat_Desc"),
            "Inventario_DSV": dsv_inventory, "OH_Club": club_inventory,
            "OH_FC_MX": fc_mx, "OH_FC_MTY": fc_mty, "OH_Total": total,
            "OH_Costo_Club_MXN": club_inventory * num(get(row, "Costo_Unit")),
            "OH_Costo_FC_MX_MXN": fc_mx * num(get(row, "Costo_Unit")),
            "OH_Costo_FC_MTY_MXN": fc_mty * num(get(row, "Costo_Unit")),
            "Clubes_Alcance": active_stores,
            "Clubes_Universo": ACTIVE_CLUB_UNIVERSE,
            "OOS_Item_Club_Count": oos_count,
            "OOS_Item_Club_Rate": oos_rate,
            "OOS_Item_Club_Real_Count": oos_count,
            "OOS_Item_Club_Real_Rate": oos_rate,
            "Tiendas_Con_OH": active_stores,
            "Tiendas_OOS_Activo": oos_count,
            "source_row_type": "historico mas reciente" if history else "sin apuesta",
            "price_record_id": item_key if history else None,
            "INICIO": history.get("last_date") if history else None,
            "price_status": "historico_disponible" if history else "sin_historico",
            "En_Historico_Precios": "SI" if history else "NO",
        }
        for name, value in mapping.items():
            if name in efi_index:
                values[efi_index[name]] = value
        history_values = tuple(
            history.get(key) if history else None
            for key in ("last_date", "first_date", "first_price", "last_date", "last_price", "delta_mxn", "delta_pct", "last_source")
        ) + (active_stores, oos_count, oos_rate)
        detail.append(tuple(values) + history_values)

    output_headers = tuple(efi_headers) + history_headers
    book = Workbook()
    summary = book.active
    summary.title = "Resumen"
    summary.append(("Ejercicio de inventario en formato EFI", None))
    summary.append(("Universo", "5,907 artículos Abarrotes; categorías 41, 43, 46, 49, 53 y 68"))
    summary.append(("Fuente de datos", str(INVENTORY)))
    summary.append(("Plantilla de campos", str(EFI_TEMPLATE)))
    summary.append(("Columnas formato EFI", len(efi_headers)))
    summary.append(("Columnas adicionales histórico/apuesta", len(history_headers)))
    summary.append(("Filas analizadas", len(detail)))
    summary.append(("Artículos cruzados contra histórico", history_matches))
    summary.append(())
    summary.append(("Estado", "Artículos"))
    for state in ("CON_INVENTARIO", "SOLO_EN_ORDEN", "SIN_INVENTARIO"):
        summary.append((state, states[state]))
    style_header(summary[8])
    summary.column_dimensions["A"].width = 28
    summary.column_dimensions["B"].width = 110

    efi_sheet = book.create_sheet("Disponibilidad_EFI_Formato")
    efi_sheet.append(output_headers)
    style_header(efi_sheet[1])
    for row in detail:
        efi_sheet.append(row)
    efi_sheet.freeze_panes = "A2"
    efi_sheet.auto_filter.ref = efi_sheet.dimensions

    source_sheet = book.create_sheet("Inventario_Origen")
    source_sheet.append(tuple(inventory_headers))
    style_header(source_sheet[1])
    for row in source_rows:
        source_sheet.append(tuple(row))
    source_sheet.freeze_panes = "A2"
    source_sheet.auto_filter.ref = source_sheet.dimensions

    methodology = book.create_sheet("Metodologia")
    methodology.append(("Campo", "Definición"))
    style_header(methodology[1])
    for row in (
        ("Fuente real", "Extracción única de inventario; el reporte EFI solo aporta nombres/orden de columnas"),
        ("Cruce de apuestas", "Histórico de precios resumen_precios_2026-11-03.csv, llave Item_Nbr/item"),
        ("Fecha_Efectiva_Apuesta", "Última fecha observada (last_date) en el histórico cruzado"),
        ("Tiendas_Activas_Inventario", "Club_con_Inventario del inventario"),
        ("OOS_Inventario_Count", "189 - Tiendas_Activas_Inventario"),
        ("OOS_Inventario_Rate", "OOS_Inventario_Count / 189"),
        ("Universo de clubes", "189 clubes activos del corte operativo utilizado como denominador"),
        ("Campos EFI no disponibles", "Ventas, Adobe y FCST quedan vacíos; OOS se calcula únicamente desde inventario"),
        ("OH_Total", "OHQty_Clubes + OHQty_FC_MX + OHQty_FC_MTY + Inventario DSV"),
        ("OH_Costo_*", "Piezas por ubicación multiplicadas por Costo_Unit"),
        ("Clubes_Alcance", "Mapeado desde Club_con_Inventario del inventario"),
        ("Naturaleza", "Extracción única de ejercicio; no sustituye EFI ni inventarios operativos"),
    ):
        methodology.append(row)
    methodology.column_dimensions["A"].width = 28
    methodology.column_dimensions["B"].width = 120

    book.save(OUTPUT)
    print(f"Salida: {OUTPUT}")
    print(f"Filas: {len(detail)} | Columnas EFI: {len(efi_headers)} + {len(history_headers)} histórico")
    print(f"Cruces contra histórico: {history_matches}")
    for state in ("CON_INVENTARIO", "SOLO_EN_ORDEN", "SIN_INVENTARIO"):
        print(f"{state}: {states[state]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
