"""Cruce local de catálogos BQ para completar y auditar atributos de ítem."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from build_inventario_plano_test import key


CATALOG_DIR_NAME = "Catálogos BQ"
# Reglas de negocio explícitas del catálogo comercial. Se aplican después del
# cruce de fuentes para corregir etiquetas heredadas o inconsistentes.
CATEGORY_NAME_OVERRIDES = {
    "49": "PASTAS",
}
DESCRIPTIVE_FIELDS = (
    "Cat_Nbr", "Cat_Desc", "Sub_Cat_Nbr", "Sub_Cat_Desc", "Cat_Sub_Cat",
    "CATID", "Direccion", "Departamento", "Division", "Comprador",
)


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _blank(value: Any) -> bool:
    return _text(value) == ""


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return [{str(k).strip(): v for k, v in row.items()} for row in csv.DictReader(stream)]


def _index(rows: list[dict[str, str]], field: str) -> dict[str, dict[str, str]]:
    return {key(row.get(field)): row for row in rows if key(row.get(field))}


def _first(*values: Any) -> Any:
    return next((value for value in values if not _blank(value)), "")


def enrich_catalog_fields(
    inventory: list[dict[str, Any]],
    catalog_dir: Path,
    audit_path: Path,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Completa nulos desde catálogos locales y escribe auditoría por ítem.

    La función es tolerante a archivos faltantes, pero reporta el problema en
    estadísticas y deja los datos originales intactos cuando no puede cruzar.
    """
    paths = {
        "categories": catalog_dir / "Catalogo_Categorias.csv",
        "catid": catalog_dir / "Catalogo_CatID.csv",
        "buyers": catalog_dir / "Catalogo_Cat_Compradores.csv",
    }
    sources: dict[str, list[dict[str, str]]] = {}
    missing_files = 0
    for name, path in paths.items():
        if path.is_file():
            sources[name] = _read_csv(path)
        else:
            sources[name] = []
            missing_files += 1

    categories_by_pair = _index(sources["categories"], "Cat_SubCat")
    categories_by_cat = _index(sources["categories"], "Categoria_NBR")
    catid_by_cat = _index(sources["catid"], "cat_id")
    buyers_by_cat = _index(sources["buyers"], "DEPT_NBR")
    enriched: list[dict[str, Any]] = []
    audit: list[dict[str, Any]] = []
    filled_fields = 0
    unresolved_items = 0

    for original in inventory:
        item = dict(original)
        cat = key(item.get("Cat_Nbr"))
        subcat = key(item.get("Sub_Cat_Nbr"))
        pair = _text(item.get("Cat_Sub_Cat")) or (f"{cat}-{subcat}" if cat and subcat else "")
        category = categories_by_pair.get(pair, {}) or categories_by_cat.get(cat, {})
        catid = catid_by_cat.get(cat, {})
        buyer = buyers_by_cat.get(cat, {})
        category_number = _first(item.get("Cat_Nbr"), category.get("Categoria_NBR"))
        category_description = CATEGORY_NAME_OVERRIDES.get(key(category_number)) or _first(
            item.get("Cat_Desc"),
            buyer.get("CATDESC"),
            category.get("Categoria"),
            catid.get("cat"),
        )
        values = {
            "Cat_Nbr": category_number,
            "Cat_Desc": category_description,
            "Sub_Cat_Nbr": _first(item.get("Sub_Cat_Nbr"), category.get("Sub_Categoria_Code")),
            "Sub_Cat_Desc": _first(item.get("Sub_Cat_Desc"), category.get("Sub_Categoria")),
            "Cat_Sub_Cat": _first(item.get("Cat_Sub_Cat"), category.get("Cat_SubCat"), pair),
            "CATID": _first(item.get("CATID"), catid.get("CATID")),
            "Direccion": _first(item.get("Direccion"), buyer.get("DIRECCION")),
            "Departamento": _first(item.get("Departamento"), buyer.get("CATDESC")),
            "Division": _first(item.get("Division"), buyer.get("DIVISION")),
            "Comprador": _first(item.get("Comprador"), buyer.get("COMPRADOR")),
        }
        completed: list[str] = []
        missing_before = [field for field in DESCRIPTIVE_FIELDS if _blank(item.get(field))]
        for field, value in values.items():
            authoritative = field == "Cat_Desc" and key(category_number) in CATEGORY_NAME_OVERRIDES
            if (authoritative or _blank(item.get(field))) and not _blank(value):
                if _text(item.get(field)) != _text(value):
                    item[field] = value
                    completed.append(field)
        missing_after = [field for field in DESCRIPTIVE_FIELDS if _blank(item.get(field))]
        filled_fields += len(completed)
        unresolved_items += bool(missing_after)
        matched_sources = []
        if category:
            matched_sources.append("Catalogo_Categorias")
        if catid:
            matched_sources.append("Catalogo_CatID")
        if buyer:
            matched_sources.append("Catalogo_Cat_Compradores")
        audit.append({
            "Item_Nbr": item.get("Item_Nbr", ""),
            "Cat_Nbr": item.get("Cat_Nbr", ""),
            "Sub_Cat_Nbr": item.get("Sub_Cat_Nbr", ""),
            "Cat_Desc": item.get("Cat_Desc", ""),
            "Sub_Cat_Desc": item.get("Sub_Cat_Desc", ""),
            "CATID": item.get("CATID", ""),
            "Faltantes_antes": ", ".join(missing_before),
            "Completados": ", ".join(completed),
            "Faltantes_despues": ", ".join(missing_after),
            "Fuentes_cruce": ", ".join(matched_sources),
            "Estatus": "OK" if not missing_after else "PENDIENTE",
        })
        enriched.append(item)

    audit_path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(audit[0]) if audit else ["Item_Nbr", "Estatus"]
    with audit_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(audit)
    return enriched, {
        "catalog_missing_files": missing_files,
        "catalog_items": len(inventory),
        "catalog_items_unresolved": unresolved_items,
        "catalog_fields_filled": filled_fields,
        "catalog_audit_rows": len(audit),
    }
