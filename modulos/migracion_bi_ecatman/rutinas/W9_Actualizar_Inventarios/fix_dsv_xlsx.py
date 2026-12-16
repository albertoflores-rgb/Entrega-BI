"""Rebuild the DSV worksheet when Excel COM cannot write its stale sheet."""
from __future__ import annotations

import csv
import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
ET.register_namespace("", NS)


def cell_ref(column: int, row: int) -> str:
    letters = ""
    while column:
        column, remainder = divmod(column - 1, 26)
        letters = chr(65 + remainder) + letters
    return f"{letters}{row}"


def make_sheet(rows: list[list[str]]) -> bytes:
    root = ET.Element(f"{{{NS}}}worksheet")
    ET.SubElement(root, f"{{{NS}}}dimension", {"ref": f"A1:L{len(rows)}"})
    views = ET.SubElement(root, f"{{{NS}}}sheetViews")
    ET.SubElement(views, f"{{{NS}}}sheetView", {"workbookViewId": "0"})
    ET.SubElement(root, f"{{{NS}}}sheetFormatPr", {"defaultRowHeight": "15"})
    data = ET.SubElement(root, f"{{{NS}}}sheetData")
    for row_number, values in enumerate(rows, 1):
        row = ET.SubElement(data, f"{{{NS}}}row", {"r": str(row_number)})
        for column, value in enumerate(values, 1):
            cell = ET.SubElement(row, f"{{{NS}}}c", {"r": cell_ref(column, row_number), "t": "inlineStr"})
            inline = ET.SubElement(cell, f"{{{NS}}}is")
            text = ET.SubElement(inline, f"{{{NS}}}t")
            text.text = value or ""
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def rebuild(source: Path, destination: Path, csv_path: Path) -> int:
    rows = list(csv.reader(csv_path.open(encoding="utf-8-sig", newline="")))
    temp = destination.with_suffix(".tmp.xlsx")
    shutil.copy2(source, temp)
    with zipfile.ZipFile(temp, "r") as source_zip:
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as output:
            for item in source_zip.infolist():
                content = source_zip.read(item.filename)
                if item.filename == "xl/worksheets/sheet4.xml":
                    content = make_sheet(rows)
                if item.filename == "xl/workbook.xml":
                    xml = content.decode("utf-8")
                    xml = xml.replace('name="DSV "', 'name="DSV"')
                    xml = xml.replace('activeTab="2"', 'activeTab="3"')
                    content = xml.encode("utf-8")
                output.writestr(item, content)
    temp.unlink()
    return len(rows)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    output = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\Inventarios x Item DSV 20261028.xlsx")
    count = rebuild(root / "backups" / "Inventarios x Item_20261028_082714.xlsx", output, Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\DSV\Catalogo_08-10-2026_tJ1MP.csv"))
    print(f"DSV reconstruido: {count} filas -> {output}")
