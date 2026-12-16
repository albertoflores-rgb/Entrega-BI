"""Lectura DRY de históricos de precios para los tableros E-Catman.

La carpeta vive en OneDrive y puede no estar sincronizada en una máquina.
Nunca adivina un archivo: selecciona el archivo más reciente por subcarpeta,
conserva la fuente en el payload y devuelve vacío si la carpeta no existe.
"""
from pathlib import Path
import re
import pandas as pd

ONEDRIVE_ROOT = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc")
PRICE_ROOT = ONEDRIVE_ROOT / "Sam´s" / "E-Catman" / "Historico de Precios" / "archivo"
SUPPORTED = {".xlsx", ".xls", ".csv", ".parquet"}
SITE_MAPPING_PATH = ONEDRIVE_ROOT.parent / "Documents" / "puppy_workspace" / "tablero_insights_com_abarrotes" / "site_mapping.csv"
SITE_CAROUSEL_PATH = ONEDRIVE_ROOT.parent / "Documents" / "puppy_workspace" / "tablero_insights_com_abarrotes" / "site_carousel_items.json"


def resolve_price_root(root=PRICE_ROOT):
    """Resuelve OneDrive aunque el nombre Sam's tenga otra normalización.

    En esta máquina coexisten variantes Unicode del nombre (una se ve como
    ``Sam\ufffds`` bajo cp1252). Nunca se compara el nombre completo: se busca
    una carpeta Sam* cuyo subárbol E-Catman/Historico de Precios/archivo
    exista y se prefiere la ruta explícita cuando está disponible.
    """
    root = Path(root)
    if root.is_dir():
        return root, None
    base = ONEDRIVE_ROOT
    candidates = [p / "E-Catman" / "Historico de Precios" / "archivo"
                  for p in base.glob("Sam*") if p.is_dir()]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate, None
    return root, f"No existe o no está sincronizada: {root}"


def latest_files_by_folder(root=PRICE_ROOT):
    root, warning = resolve_price_root(root)
    if warning:
        return [], warning
    folders = [p for p in root.iterdir() if p.is_dir()]
    result = []
    for folder in folders:
        files = [p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED]
        if files:
            result.append(max(files, key=lambda p: p.stat().st_mtime))
    # Si el nivel raíz también tiene archivos, se toma el más reciente como
    # una carpeta lógica raíz; así se cubren ambos layouts de OneDrive.
    root_files = [p for p in root.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED]
    if root_files:
        result.append(max(root_files, key=lambda p: p.stat().st_mtime))
    return sorted(result), None


def _norm_col(value):
    text = str(value).strip().upper()
    return re.sub(r"[^A-Z0-9]+", "", text)


def _read_price_file(path):
    """Lee los XLSX/CSV con encabezado desplazado y columnas variables."""
    suffix = path.suffix.lower()
    if suffix == ".parquet":
        return pd.read_parquet(path)
    if suffix == ".csv":
        return pd.read_csv(path, encoding="utf-8-sig")
    raw = pd.read_excel(path, sheet_name=0, header=None)
    header = None
    for i in range(min(25, len(raw))):
        names = {_norm_col(v) for v in raw.iloc[i].tolist() if pd.notna(v)}
        if any("ITEM" in name for name in names) and any("PRECIOREGULAR" in name for name in names):
            header = i
            break
    if header is None:
        raise ValueError(f"No se encontró encabezado de precios en {path.name}")
    return pd.read_excel(path, sheet_name=0, header=header)


def _find_col(columns, *needles):
    columns = list(columns)
    for needle in needles:
        key = _norm_col(needle)
        # Para "% AHORRO" no confundir el importe AHORRO con el porcentaje:
        # el símbolo se elimina al normalizar, por eso se prioriza el nombre
        # crudo que conserva '%' o una etiqueta explícita de porcentaje.
        if '%' in str(needle) or 'PORC' in str(needle).upper():
            candidates = []
            for original in columns:
                raw = str(original).upper()
                if 'AHORRO' in raw and ('% AHORRO' in raw or raw.startswith('%') or 'PORC' in raw):
                    candidates.append(original)
            if candidates:
                return candidates[0]
        for original in columns:
            if key == _norm_col(original):
                return original
        for original in columns:
            if key in _norm_col(original):
                return original
    return None


def _norm_text(value):
    return re.sub(r"[^A-Z0-9]+", "", str(value or "").upper())


def _load_visibility_snapshot(item_nbrs):
    """Cruza el snapshot Home/arte existente sin inferir no-visibilidad.

    site_mapping.csv aporta el match por Item_Nbr y flags/páginas; el JSON de
    carruseles aporta el catálogo de páginas/títulos para enriquecer títulos
    cuando el texto del item coincide. Si un item no está en el snapshot se
    devuelve N/D, nunca ``No visible``.
    """
    base = {str(int(x)): {"Visibilidad_Home": "N/D", "Arte_Carrusel": "N/D", "Paginas_Visibilidad": "N/D", "Titulos_Arte_Carrusel": "N/D", "Visibility_Note": "Sin snapshot para este item/departamento; no se puede concluir visibilidad."} for x in item_nbrs}
    if not SITE_MAPPING_PATH.exists():
        return base, False, "Falta site_mapping.csv"
    mapping = pd.read_csv(SITE_MAPPING_PATH, encoding="utf-8-sig", low_memory=False)
    mapping["Item_Nbr"] = pd.to_numeric(mapping["Item_Nbr"], errors="coerce")
    mapping = mapping.dropna(subset=["Item_Nbr"]).drop_duplicates("Item_Nbr")
    carousel_lookup = {}
    if SITE_CAROUSEL_PATH.exists():
        import json
        raw = json.loads(SITE_CAROUSEL_PATH.read_text(encoding="utf-8"))
        for page in raw.get("pages", []):
            page_name = page.get("page", "")
            for carousel in page.get("carousels", []):
                title = carousel.get("titulo", "")
                for item in carousel.get("items", []):
                    carousel_lookup.setdefault(_norm_text(item), []).append(f"{page_name}: {title}")
    for _, row in mapping.iterrows():
        key = str(int(row["Item_Nbr"]))
        if key not in base:
            continue
        pages = str(row.get("Visto_En") or "").strip()
        home = row.get("match_Home")
        home_value = "Visible" if bool(home) else "No visible"
        carousel_values = []
        for col in ("match_Home_carrusel", "match_Despensa_carrusel", "match_Socio de Negocio_carrusel"):
            value = row.get(col)
            if pd.notna(value) and str(value).strip():
                carousel_values.append(str(value).strip())
        product_values = []
        for col in ("match_Home_producto", "match_Despensa_producto", "match_Socio de Negocio_producto"):
            value = row.get(col)
            if pd.notna(value) and str(value).strip():
                product_values.append(str(value).strip())
        desc_key = _norm_text(row.get("Item_Desc", ""))
        json_titles = []
        for item_key, labels in carousel_lookup.items():
            if desc_key and (desc_key in item_key or item_key in desc_key):
                json_titles.extend(labels)
        titles = list(dict.fromkeys(carousel_values + product_values + json_titles))
        base[key] = {
            "Visibilidad_Home": home_value,
            "Arte_Carrusel": "Sí" if titles else ("No" if pages and pages != "Ninguno" else "No visible"),
            "Paginas_Visibilidad": pages if pages and pages != "Ninguno" else "Ninguna",
            "Titulos_Arte_Carrusel": " | ".join(titles) if titles else "N/D",
            "Visibility_Note": "Snapshot Home/arte disponible; estado observado en la captura." 
        }
    return base, True, None


def load_price_history(root=PRICE_ROOT, item_nbrs=None):
    """Carga los últimos archivos por subcarpeta y normaliza precios.

    Devuelve filas reales de los archivos seleccionados, más un subconjunto
    emparejado al universo del tablero por Item_Nbr. Los datos se usan en el
    payload; no es solamente un inventario de fuentes.
    """
    files, warning = latest_files_by_folder(root)
    if warning:
        return {"available": False, "warning": warning, "files": [], "rows": [], "matched_rows": [], "n_rows": 0, "n_matched": 0}
    item_set = {str(int(x)) for x in item_nbrs} if item_nbrs is not None else None
    rows = []
    errors = []
    for path in files:
        try:
            frame = _read_price_file(path)
            item_col = _find_col(frame.columns, "ITEM ID", "ITEM_NBR", "ITEM")
            if not item_col:
                raise ValueError("sin columna ITEM/ITEM ID")
            mapping = {
                "Item_Nbr": item_col,
                "Cat_Nbr": _find_col(frame.columns, "CAT"),
                "Item_Desc": _find_col(frame.columns, "ITEM DESC"),
                "Precio_Regular": _find_col(frame.columns, "PRECIO REGULAR"),
                "Precio_Especial": _find_col(frame.columns, "PRECIO ESPECIAL"),
                "Ahorro": _find_col(frame.columns, "AHORRO"),
                "Ahorro_Pct": _find_col(frame.columns, "% AHORRO", "AHORRO %"),
                "Proveedor": _find_col(frame.columns, "PROVEEDOR", "FUENTE"),
                "Promo": _find_col(frame.columns, "PROMO"),
                "Inicio": _find_col(frame.columns, "INICIO"),
                "Fin": _find_col(frame.columns, "FIN"),
                "Status": _find_col(frame.columns, "STATUS", "STATUS"),
            }
            for _, record in frame.iterrows():
                item = pd.to_numeric(record[mapping["Item_Nbr"]], errors="coerce")
                if pd.isna(item):
                    continue
                out = {"source_folder": path.parent.name, "source_file": path.name, "Item_Nbr": int(item)}
                for target, column in mapping.items():
                    if target in {"Item_Nbr", "Cat_Nbr"} or not column:
                        continue
                    value = record[column]
                    if pd.isna(value):
                        value = None
                    elif target in {"Inicio", "Fin"}:
                        value = pd.Timestamp(value).strftime("%Y-%m-%d") if not isinstance(value, str) else value
                    elif target.startswith("Precio") or target in {"Ahorro", "Ahorro_Pct"}:
                        value = float(value) if pd.notna(pd.to_numeric(value, errors="coerce")) else None
                    else:
                        value = str(value).strip()
                    out[target] = value
                if mapping["Cat_Nbr"]:
                    cat = pd.to_numeric(record[mapping["Cat_Nbr"]], errors="coerce")
                    out["Cat_Nbr"] = int(cat) if pd.notna(cat) else None
                rows.append(out)
        except Exception as exc:
            errors.append({"file": str(path), "error": str(exc)})
    # Promociones vigentes únicamente: los archivos seleccionados son los
    # últimos por carpeta, pero pueden contener histórico dentro del mismo
    # corte. Excluir todo lo que no esté vigente al día de ejecución.
    today = pd.Timestamp.today().normalize()
    current_rows = []
    for row in rows:
        start = pd.to_datetime(row.get("Inicio"), errors="coerce")
        end = pd.to_datetime(row.get("Fin"), errors="coerce")
        status = str(row.get("Status") or "").strip().lower()
        has_dates = pd.notna(start) or pd.notna(end)
        in_window = (pd.isna(start) or start.normalize() <= today) and (pd.isna(end) or end.normalize() >= today)
        status_current = status in {"vigente", "activo", "active", "valid", "current"}
        if (has_dates and in_window) or (not has_dates and status_current):
            current_rows.append(row)
    rows = current_rows
    matched = [row for row in rows if item_set is None or str(row["Item_Nbr"]) in item_set]
    visibility, visibility_available, visibility_warning = _load_visibility_snapshot(
        [row["Item_Nbr"] for row in matched]
    )
    for row in matched:
        row.update(visibility.get(str(row["Item_Nbr"]), {
            "Visibilidad_Home": "N/D", "Arte_Carrusel": "N/D",
            "Paginas_Visibilidad": "N/D", "Titulos_Arte_Carrusel": "N/D",
            "Visibility_Note": "Sin snapshot para este item/departamento; no se puede concluir visibilidad."
        }))
    manifest = [{"folder": p.parent.name, "file": str(p), "mtime": p.stat().st_mtime} for p in files]
    warning = None if not errors else "Algunos archivos no pudieron leerse"
    if visibility_warning:
        warning = visibility_warning if warning is None else f"{warning}; {visibility_warning}"
    return {"available": bool(rows), "warning": warning, "files": manifest, "rows": rows, "matched_rows": matched, "n_rows": len(rows), "n_matched": len(matched), "errors": errors, "visibility_available": visibility_available, "visibility_source": {"site_mapping": str(SITE_MAPPING_PATH), "site_carousel_items": str(SITE_CAROUSEL_PATH)}}


def source_manifest(root=PRICE_ROOT):
    files, warning = latest_files_by_folder(root)
    return {
        "root": str(resolve_price_root(root)[0]),
        "files": [{"folder": p.parent.name, "file": str(p), "mtime": p.stat().st_mtime} for p in files],
        "warning": warning,
    }
