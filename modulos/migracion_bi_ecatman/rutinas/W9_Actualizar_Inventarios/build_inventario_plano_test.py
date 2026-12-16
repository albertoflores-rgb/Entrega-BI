"""Construye una prueba del reemplazo plano de ``Inventario Plano``.

No modifica ``Inventarios x Item.xlsx``. La salida es un libro nuevo con:
- Inventario Plano: una fila por item, BQ + DSV + el último histórico/promoción de cada carpeta.
- DSV: snapshot completo usado en el cruce.
- Metadatos: fuentes, corte y validaciones.

La consulta BQ es la misma del flujo EFI; el cambio de fuente se prueba aquí
antes de conectarlo a W10/W9. Las fuentes históricas se descubren de forma
recursiva y se unen por Item_Nbr, Item Number, Item o UPC.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from google.cloud import bigquery
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_QUERY = ROOT / "query_efi_inventario_click_fy2025_fy2026_insights.sql"
DEFAULT_BASE = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman")
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "Inventario_Plano_PRUEBA.xlsx"
FORMAT_TEMPLATE = Path(__file__).resolve().parent / "Inventario_Plano_Formato_Contrato.xlsx"
PROJECT = "wmt-intl-cons-mx-users"
KEY_ALIASES = {"item_nbr", "item number", "item_number", "item", "upc", "upc_nbr"}
HISTORY_TOKENS = ("promo", "promoc", "precio", "price", "descuento", "discount", "offer", "vigencia", "especial")
STATUS_TOKENS = ("status", "estatus", "estado", "situacion", "vigencia", "vigente")
START_DATE_TOKENS = ("inicio", "fecha inicio", "vigencia inicio", "start", "desde")
END_DATE_TOKENS = ("fin", "fecha fin", "vigencia fin", "end", "hasta")


def header_matches(header: str, tokens: tuple[str, ...]) -> bool:
    """Reconoce encabezados compuestos sin confundir acentos o mayúsculas."""
    normalized = normalized_header(header)
    return any(token == normalized or token in normalized for token in tokens)

ACTIVE_VALUES = ("vigente", "activo", "activa", "active", "current", "si", "sí", "yes")
INACTIVE_VALUES = ("vencido", "vencida", "expirado", "expirada", "cancelado", "cancelada", "inactivo", "inactiva", "no")


def excel_value(value: Any) -> Any:
    if isinstance(value, str):
        return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", value)
    return value


def key(value: Any) -> str:
    text = "" if value is None else str(value).strip()
    # DSV entrega UPC como texto con comilla inicial de Excel: '981...
    text = text.lstrip("'").replace("'", "")
    if re.fullmatch(r"\d+\.0+", text):
        text = text.split(".", 1)[0]
    return text


def dsv_numeric(value: Any) -> Any:
    normalized = key(value)
    return int(normalized) if normalized.isdigit() else normalized


def load_format_contract(path: Path) -> tuple[list[str], list[str]]:
    """Lee las dos primeras filas del formato editado sin cargar 234k filas."""
    if not path.is_file():
        raise FileNotFoundError(f"No existe formato de referencia: {path}")
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as archive:
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in si.findall(".//m:t", ns)) for si in root.findall("m:si", ns)]
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        rows = sheet.findall(".//m:sheetData/m:row", ns)
        values = []
        for row in rows[:2]:
            current = []
            for cell in row.findall("m:c", ns):
                reference = cell.attrib.get("r", "A1")
                letters = re.match(r"[A-Z]+", reference).group(0)
                column = 0
                for letter in letters:
                    column = column * 26 + ord(letter) - 64
                while len(current) < column:
                    current.append("")
                value = cell.find("m:v", ns)
                if value is None:
                    inline = cell.find("m:is/m:t", ns)
                    parsed = inline.text if inline is not None else ""
                elif cell.attrib.get("t") == "s":
                    parsed = shared[int(value.text)]
                else:
                    parsed = value.text or ""
                current[column - 1] = parsed
            values.append(current)
    if len(values) < 2 or not values[1]:
        raise ValueError(f"El formato no tiene encabezados en fila 2: {path}")
    width = len(values[1])
    groups = (values[0] + [""] * width)[:width]
    headers = values[1]
    headers = ["Inventario Total" if header == "OH OPD + DSV" else header for header in headers]
    return groups, headers


def query_rows(query_path: Path) -> list[dict[str, Any]]:
    client = bigquery.Client(project=PROJECT)
    job = client.query(query_path.read_text(encoding="utf-8"),
                       job_config=bigquery.QueryJobConfig(use_query_cache=True))
    return [dict(row) for row in job.result()]


def load_dsv(dsv_dir: Path) -> tuple[Path, list[str], list[dict[str, Any]]]:
    files = sorted(dsv_dir.glob("*.csv"), key=lambda p: p.stat().st_mtime_ns, reverse=True)
    if not files:
        raise FileNotFoundError(f"No hay CSV DSV en {dsv_dir}")
    source = files[0]
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or not {"UPC", "Inventario"}.issubset(rows[0]):
        raise ValueError(f"DSV sin columnas UPC/Inventario: {source}")
    return source, list(rows[0]), rows


def find_header(rows: list[tuple[Any, ...]]) -> tuple[int, list[str]] | None:
    for index, row in enumerate(rows[:10]):
        headers = [str(value or "").strip() for value in row]
        normalized = {header.lower() for header in headers}
        if normalized & KEY_ALIASES:
            return index, headers
    return None


def normalized_header(value: Any) -> str:
    text = "" if value is None else str(value).strip().lower()
    return "".join(
        char for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    )


def parse_history_date(value: Any) -> dt.date | None:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    text = str(value or "").strip()
    if not text:
        return None
    for pattern in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%y"):
        try:
            return dt.datetime.strptime(text[:10], pattern).date()
        except ValueError:
            continue
    return None


def is_current_history_row(headers: list[str], values: tuple[Any, ...], today: dt.date | None = None) -> bool:
    """Conserva sólo promociones activas a la fecha de construcción.

    Los históricos cambian de formato entre equipos, por eso las columnas de
    estatus y vigencia son detectadas por alias. Si una fuente no trae esas
    columnas, se conserva: sigue siendo un snapshot válido de precio.
    """
    today = today or dt.date.today()
    normalized = [normalized_header(header) for header in headers]
    status_indexes = [i for i, header in enumerate(headers) if header_matches(header, STATUS_TOKENS)]
    for index in status_indexes:
        status = normalized_header(values[index] if index < len(values) else "")
        if any(token in status for token in INACTIVE_VALUES):
            return False
        if status and any(token in status for token in ACTIVE_VALUES):
            break

    start_indexes = [i for i, header in enumerate(headers) if header_matches(header, START_DATE_TOKENS)]
    end_indexes = [i for i, header in enumerate(headers) if header_matches(header, END_DATE_TOKENS)]
    starts = [parse_history_date(values[i]) for i in start_indexes if i < len(values)]
    ends = [parse_history_date(values[i]) for i in end_indexes if i < len(values)]
    starts = [value for value in starts if value]
    ends = [value for value in ends if value]
    if starts and max(starts) > today:
        return False
    if ends and min(ends) < today:
        return False
    return True


def validate_history_downloads(history_dir: Path) -> list[Path]:
    """Valida los últimos archivos descargados antes de consumirlos.

    La selección replica ``load_history``: un archivo XLSX por carpeta, el más
    reciente. Si falta una fuente o Excel no puede abrirla, la corrida se
    detiene en vez de publicar un inventario con históricos silenciosamente
    incompletos.
    """
    from openpyxl import load_workbook

    latest_by_folder: dict[Path, Path] = {}
    for candidate in history_dir.rglob("*.xlsx"):
        if candidate.name.startswith("Inventario_Plano_PRUEBA"):
            continue
        current = latest_by_folder.get(candidate.parent)
        if current is None or candidate.stat().st_mtime_ns > current.stat().st_mtime_ns:
            latest_by_folder[candidate.parent] = candidate
    if not latest_by_folder:
        raise FileNotFoundError(f"No se encontraron históricos XLSX en {history_dir}")

    selected = sorted(latest_by_folder.values(), key=lambda p: p.stat().st_mtime_ns)
    invalid: list[str] = []
    for path in selected:
        try:
            book = load_workbook(path, read_only=True, data_only=True)
            if not book.sheetnames:
                invalid.append(f"{path} (sin hojas)")
            book.close()
        except Exception as exc:
            invalid.append(f"{path} ({exc})")
    if invalid:
        raise RuntimeError("Históricos descargados inválidos: " + "; ".join(invalid))
    return selected


def load_history(history_dir: Path, target_keys: set[str]) -> tuple[list[str], dict[str, dict[str, Any]], list[str]]:
    """Carga históricos sin asumir un nombre fijo ni una sola hoja."""
    from openpyxl import load_workbook

    merged: dict[str, dict[str, Any]] = {}
    output_fields: list[str] = []
    sources: list[str] = []
    # Una sola versión por carpeta: la más reciente disponible. Esto evita
    # cargar cientos de cortes históricos cuando solo necesitamos el estado
    # vigente de cada fuente/categoría.
    latest_by_folder: dict[Path, Path] = {}
    for candidate in history_dir.rglob("*.xlsx"):
        if candidate.name.startswith("Inventario_Plano_PRUEBA"):
            continue
        folder = candidate.parent
        current = latest_by_folder.get(folder)
        if current is None or candidate.stat().st_mtime_ns > current.stat().st_mtime_ns:
            latest_by_folder[folder] = candidate
    selected_files = sorted(latest_by_folder.values(), key=lambda p: p.stat().st_mtime_ns)
    for path in selected_files:
        try:
            book = load_workbook(path, read_only=True, data_only=True)
        except Exception:
            continue
        try:
            for sheet in book.worksheets:
                rows = list(sheet.iter_rows(min_row=1, max_row=10, values_only=True))
                found = find_header(rows)
                if not found:
                    continue
                header_row, headers = found
                lowered = [normalized_header(header) for header in headers]
                key_index = next(i for i, value in enumerate(lowered) if value in KEY_ALIASES)
                selected = {
                    index: header for index, header in enumerate(headers)
                    if header and (
                        index == key_index
                        or header_matches(header, HISTORY_TOKENS)
                        or header_matches(header, STATUS_TOKENS)
                        or header_matches(header, START_DATE_TOKENS)
                        or header_matches(header, END_DATE_TOKENS)
                    )
                }
                fields = [f"Historico_{header}" for index, header in selected.items() if index != key_index]
                for field in fields:
                    if field not in output_fields:
                        output_fields.append(field)
                for values in sheet.iter_rows(min_row=header_row + 2, values_only=True):
                    item = key(values[key_index] if key_index < len(values) else None)
                    if not item or item not in target_keys or not is_current_history_row(headers, values):
                        continue
                    record = merged.setdefault(item, {})
                    for index, header in selected.items():
                        if index == key_index or index >= len(values):
                            continue
                        value = values[index]
                        if value not in (None, ""):
                            record[f"Historico_{header}"] = value
                sources.append(f"{path.name}:{sheet.title}")
        finally:
            book.close()
    return output_fields, merged, sources


def write_book(output: Path, inventory: list[dict[str, Any]], dsv_source: Path,
               dsv_headers: list[str], dsv_rows: list[dict[str, Any]],
               history_fields: list[str], history: dict[str, dict[str, Any]],
               history_sources: list[str], format_template: Path = FORMAT_TEMPLATE) -> dict[str, int]:
    dsv_by_upc = {key(row.get("UPC")): row for row in dsv_rows if key(row.get("UPC"))}
    group_headers, headers = load_format_contract(format_template)
    # DSV se cruza por UPC cuando BQ entrega UPC; si no, queda explícito en 0.
    rows: list[list[Any]] = []
    matches = 0
    history_matches = 0
    total_index = headers.index("Inventario Total")
    club_index = headers.index("OH_Club")
    dsv_index = headers.index("Inventario_DSV")
    fc_mx_index = headers.index("OH_FC_MX")
    fc_mty_index = headers.index("OH_FC_MTY")
    total_mismatches = 0
    for item in inventory:
        item_key = key(item.get("Item_Nbr"))
        # Regla EFI/DSV: Item_Nbr de BQ = UPC del DSV, sin comilla inicial.
        upc = key(item.get("UPC") or item.get("UPC_Nbr") or item_key)
        dsv = dsv_by_upc.get(upc, {})
        if dsv:
            matches += 1
        historic = history.get(item_key, {})
        history_matches += bool(historic)
        source = dict(item)
        source["Item Nbr"] = item_key
        source["Inventario_DSV"] = dsv_numeric(dsv.get("Inventario", 0))
        # Regla única de inventario total. No usar OH_Total de BQ porque ese
        # campo no incluye DSV; tampoco conservar el valor heredado del formato.
        subcategory = str(item.get("Sub_Cat_Nbr") or "").strip().split(".", 1)[0]
        source["Inventario Total"] = (
            float(dsv.get("Inventario") or 0)
            + float(item.get("OH_FC_MX") or 0)
            + float(item.get("OH_FC_MTY") or 0)
            + (0 if subcategory in {"91", "97"} else float(item.get("OH_Club") or 0))
        )
        # Construcción por nombre contra el formato editado por el usuario.
        values = [historic.get(header, source.get(header, "")) for header in headers]
        expected_total = sum(float(values[index] or 0) for index in (
            club_index, dsv_index, fc_mx_index, fc_mty_index
        ))
        prior_total = float(values[total_index] or 0)
        total_mismatches += abs(prior_total - expected_total) > 0.005
        # La asignación posterior es deliberada: si el histórico o el formato
        # trae Inventario Total, queda descartado y nunca arrastra el día previo.
        values[total_index] = expected_total
        rows.append(values)

    book = Workbook(write_only=True)
    plano = book.create_sheet("Inventario Plano")
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="1F4E78")
    def styled_header(sheet, values):
        cells = []
        for value in values:
            cell = WriteOnlyCell(sheet, value=value)
            cell.font = header_font
            cell.fill = header_fill
            cells.append(cell)
        sheet.append(cells)
    styled_header(plano, group_headers)
    styled_header(plano, headers)
    for row in rows:
        plano.append([excel_value(value) for value in row])
    dsv_sheet = book.create_sheet("DSV")
    styled_header(dsv_sheet, dsv_headers)
    for row in dsv_rows:
        values = []
        for header in dsv_headers:
            value = dsv_numeric(row.get(header)) if str(header).strip().upper() == "UPC" else row.get(header, "")
            values.append(excel_value(value))
        dsv_sheet.append(values)
    meta = book.create_sheet("Metadatos")
    styled_header(meta, ("Campo", "Valor"))
    metadata = [
        ("Naturaleza", "PRUEBA; no sustituye Inventarios x Item.xlsx"),
        ("Fecha de generación", dt.datetime.now().isoformat(timespec="seconds")),
        ("Fuente BQ", str(DEFAULT_QUERY)),
        ("Fuente DSV", str(dsv_source)),
        ("Fuentes históricos", " | ".join(history_sources) or "No encontrados"),
        ("Filas BQ", len(inventory)),
        ("Matches DSV", matches),
        ("Matches históricos", history_matches),
        ("Inventario Total fórmula", "Sub_Cat_Nbr 91/97: Inventario_DSV + OH_FC_MX + OH_FC_MTY; resto: OH_Club + Inventario_DSV + OH_FC_MX + OH_FC_MTY"),
        ("Inventario Total discrepancias corregidas", total_mismatches),
        ("Campos OOS", ", ".join(h for h in headers if "OOS" in h.upper())),
        ("Campos promoción/histórico", ", ".join(history_fields)),
    ]
    for row in metadata:
        meta.append([excel_value(value) for value in row])
    for sheet in (plano, dsv_sheet, meta):
        sheet.freeze_panes = "A2"
    output.parent.mkdir(parents=True, exist_ok=True)
    book.save(output)
    return {
        "rows": len(rows),
        "dsv_matches": matches,
        "history_matches": history_matches,
        "inventario_total_mismatches_corrected": total_mismatches,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--query", type=Path, default=DEFAULT_QUERY)
    parser.add_argument("--base-dir", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--history-dir", type=Path, default=ROOT / "rutinas" / "historico_precios" / "archivo")
    parser.add_argument("--format-template", type=Path, default=FORMAT_TEMPLATE)
    args = parser.parse_args()
    inventory = query_rows(args.query)
    inventory_dir = args.base_dir / "Inventarios"
    dsv_source, dsv_headers, dsv_rows = load_dsv(inventory_dir / "DSV")
    target_keys = {key(row.get("Item_Nbr")) for row in inventory if key(row.get("Item_Nbr"))}
    history_fields, history, history_sources = load_history(args.history_dir, target_keys)
    stats = write_book(args.output, inventory, dsv_source, dsv_headers, dsv_rows,
                       history_fields, history, history_sources, args.format_template)
    print(json.dumps({"output": str(args.output), **stats}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
