# -*- coding: utf-8 -*-
"""Construye la pestaña de eventos y FCST de noviembre de Total Departamentos."""
import json
import pathlib
import sys

import openpyxl
import pandas as pd

from _common import compute_evento_amx, get_team_cfg, team_dir
from teams_config import ABARROTES_CAT_NBRS, TEAMS, all_cat_nbrs_universe

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fcst_alignment import alignment_factor

TEAM_SHEETS = {
    "perecederos": "Fresh", "salud_bienestar": "Consumibles",
    "impulso": "Impulso", "seasonal": "Temporada",
    "apparel": "Ropa", "tecnologia": "Tecnología",
}
TEAM_LABELS = {key: cfg["area"] for key, cfg in TEAMS.items()}
TEAM_LABELS["abarrotes"] = "Abarrotes"


def norm(value):
    return " ".join(str(value).lower().split()) if value is not None else ""


def find_fcst_file(root, filename):
    return next(root.rglob(filename))


def read_team_fcst(path, sheet_name, allowed):
    fcst_scale = alignment_factor()
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    header_idx = next(
        i for i, row in enumerate(rows[:8])
        if any(norm(h) in ("cat", "id") for h in row)
        and any(norm(h) == "bp" or norm(h).startswith("bp ") for h in row)
    )
    header = rows[header_idx]
    cat_idx = next(i for i, h in enumerate(header) if norm(h) in ("cat", "id"))
    bp_idx = next(i for i, h in enumerate(header) if norm(h) == "bp" or norm(h).startswith("bp "))
    ly_idx = next((i for i, h in enumerate(header) if norm(h) in ("nov 2025", "nov2025")), None)
    vobo_idx = next((i for i, h in enumerate(header)
                     if "fcst" in norm(h) and "vobo" in norm(h)), None)
    result = {}
    for row in rows[header_idx + 1:]:
        cat = row[cat_idx]
        if isinstance(cat, (int, float)) and not isinstance(cat, bool) and int(cat) in allowed:
            result[int(cat)] = {
                "fcst_oct": float(row[bp_idx]) * fcst_scale,
                "ly_oct": row[ly_idx] if ly_idx is not None else None,
                "fcst_vobo": row[vobo_idx] if vobo_idx is not None else None,
                "source": sheet_name,
                "team": next(k for k, v in TEAM_SHEETS.items() if v == sheet_name),
            }
    wb.close()
    return result


def _norm_header(value):
    return " ".join(str(value or "").lower().split())


def read_abarrotes_fcst(path):
    fcst_scale = alignment_factor()
    """Lee FCST por categoría sin depender de posiciones históricas.

    La hoja Abarrotes cambió de layout: las categorías viven en filas y los
    campos se identifican por encabezado (`oct 2025`, `BP Oct 2026`, etc.).
    Si el libro no está disponible, usa el total publicado por el tablero
    Abarrotes como fallback explícito, repartido solo como total de categoría
    41 para no inventar cifras por categoría.
    """
    try:
        wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
        ws = wb["Abarrotes"]
        header_row = next(
            row for row in range(1, min(ws.max_row, 15) + 1)
            if _norm_header(ws.cell(row, 2).value) == "id"
        )
        headers = {
            col: _norm_header(ws.cell(header_row, col).value)
            for col in range(1, ws.max_column + 1)
        }
        id_col = next(col for col, value in headers.items() if value == "id")
        ly_col = next((col for col, value in headers.items() if value in {"nov 2025", "nov2025", "dic 2025"}), None)
        bp_col = next(
            col for col, value in headers.items()
            if value.startswith("bp dic 2026") or value == "bp"
        )
        vobo_col = next(
            (col for col, value in headers.items() if "fcst" in value and "vobo" in value),
            None,
        )
        result = {}
        for row in range(header_row + 1, ws.max_row + 1):
            raw_cat = ws.cell(row, id_col).value
            if not isinstance(raw_cat, (int, float)) or isinstance(raw_cat, bool):
                continue
            cat = int(raw_cat)
            if cat not in ABARROTES_CAT_NBRS:
                continue
            result[cat] = {
                "fcst_oct": ws.cell(row, bp_col).value * fcst_scale,
                "ly_oct": ws.cell(row, ly_col).value if ly_col else None,
                "fcst_vobo": ws.cell(row, vobo_col).value if vobo_col else None,
                "source": "Abarrotes", "team": "abarrotes",
            }
        wb.close()
        if result:
            return result
    except (FileNotFoundError, KeyError, StopIteration, OSError):
        pass

    # Fallback: el tablero oficial publica el total consolidado de Abarrotes.
    fallback = pathlib.Path(
        r"C:\Users\a0f07dn\Documents\puppy_workspace\tablero_insights_com_abarrotes\oct_data.json"
    )
    if fallback.exists():
        with fallback.open(encoding="utf-8") as fh:
            payload = json.load(fh)
        total = payload.get("todos", {}).get("kpis", {}).get("fcst_total")
        if total is not None:
            return {
                41: {
                    "fcst_oct": total, "ly_oct": None, "fcst_vobo": None,
                    "source": "Insights Abarrotes (total)", "team": "abarrotes",
                }
            }
    raise FileNotFoundError("No se encontró FCST de Abarrotes ni fallback en Insights Abarrotes")


def num(value):
    return float(value) if value is not None and pd.notna(value) else None


def build(suffix, full, fcst_by_cat, area):
    frame = full if suffix == "" else full[full["Status"] != "D"]
    cat_agg = pd.read_csv(out_dir / f"cat_agg{suffix}.csv").set_index("Cat_Nbr")
    ytd = frame.groupby("Cat_Nbr")[["Com_Pesos_YTD", "Com_Pesos_YTDLY"]].sum()
    categories = []
    for cat in all_cat_nbrs_universe():
        if cat not in cat_agg.index:
            continue
        actual = fcst_by_cat.get(cat)
        cat_desc = cat_agg.loc[cat, "Cat_Desc"]
        ytdly = ytd.loc[cat, "Com_Pesos_YTDLY"] if cat in ytd.index else 0
        crec_ytd = None if not ytdly else (ytd.loc[cat, "Com_Pesos_YTD"] - ytdly) / ytdly
        if actual and actual.get("ly_oct") is None:
            actual["ly_oct"] = frame.loc[frame["Cat_Nbr"] == cat, "Com_Pesos_DEC_TOTAL_LY"].sum()
        if not actual or num(actual["fcst_oct"]) is None or num(actual["ly_oct"]) in (None, 0):
            categories.append({
                "cat_nbr": int(cat), "cat_desc": cat_desc, "team": "Sin FCST asignado",
                "fcst_oct": None, "ly_oct": None, "fcst_vobo": None,
                "growth_needed": None, "crec_mtd_actual": num(cat_agg.loc[cat, "Crec_Com_MTD"]),
                "crec_l7d_actual": num(cat_agg.loc[cat, "Crec_Com_L7D"]),
                "crec_ytd_actual": num(crec_ytd), "com_mtd_actual": num(cat_agg.loc[cat, "Com_Pesos_MTD"]),
            "com_ytd_actual": num(ytd.loc[cat, "Com_Pesos_YTD"]) if cat in ytd.index else None,
            "com_ytd_ly": num(ytdly) if cat in ytd.index else None,
                "com_ytd_actual": num(ytd.loc[cat, "Com_Pesos_YTD"]) if cat in ytd.index else None,
                "com_ytd_ly": num(ytdly) if cat in ytd.index else None,
                "trend_estimate": None, "gap": None, "gap_pct": None, "risk": "Sin FCST asignado",
            })
            continue
        fcst, ly = num(actual["fcst_oct"]), num(actual["ly_oct"])
        growth_needed = (fcst - ly) / ly
        trend = ly * (1 + crec_ytd) if crec_ytd is not None else None
        gap = trend - fcst if trend is not None else None
        gap_pct = gap / fcst if gap is not None and fcst else None
        risk = "Sin dato" if crec_ytd is None else (
            "Alto" if crec_ytd < growth_needed - 0.05 else
            "Moderado" if crec_ytd < growth_needed else "Bajo"
        )
        categories.append({
            "cat_nbr": int(cat), "cat_desc": cat_desc,
            "team": TEAM_LABELS.get(actual["team"], actual["team"]),
            "fcst_oct": round(fcst, 2), "ly_oct": round(ly, 2),
            "fcst_vobo": num(actual["fcst_vobo"]),
            "growth_needed": round(growth_needed, 4),
            "crec_mtd_actual": num(cat_agg.loc[cat, "Crec_Com_MTD"]),
            "crec_l7d_actual": num(cat_agg.loc[cat, "Crec_Com_L7D"]),
            "crec_ytd_actual": num(crec_ytd), "com_mtd_actual": num(cat_agg.loc[cat, "Com_Pesos_MTD"]),
            "trend_estimate": round(trend, 2) if trend is not None else None,
            "gap": round(gap, 2) if gap is not None else None,
            "gap_pct": round(gap_pct, 4) if gap_pct is not None else None,
            "risk": risk,
        })
    categories.sort(key=lambda row: row["fcst_oct"] or -1, reverse=True)
    assigned = [row for row in categories if row["fcst_oct"] is not None]
    tab1_path = out_dir / "dashboard_data.json"
    with tab1_path.open(encoding="utf-8") as fh:
        tab1 = json.load(fh)
    k1 = tab1["todos" if suffix == "" else "sin_baja"]["kpis"]
    tot_ytd = frame["Com_Pesos_YTD"].sum()
    tot_ytdly = frame["Com_Pesos_YTDLY"].sum()
    fcst_total = sum(row["fcst_oct"] for row in assigned)
    ly_total = sum(row["ly_oct"] for row in assigned)
    trend_total = sum(row["trend_estimate"] for row in assigned if row["trend_estimate"] is not None)
    vobo = [row["fcst_vobo"] for row in assigned if row["fcst_vobo"] is not None]
    growth = (fcst_total - ly_total) / ly_total if ly_total else None
    gap = trend_total - fcst_total
    kpis = {
        "fcst_total": round(fcst_total, 2), "ly_total": round(ly_total, 2),
        "fcst_vobo_total": round(sum(vobo), 2) if vobo else None,
        "growth_needed_total": round(growth, 4) if growth is not None else None,
        "crec_mtd_actual_total": k1["com_mtd_growth"], "crec_l7d_actual_total": k1["com_l7d_growth"],
        "crec_ytd_actual_total": round((tot_ytd - tot_ytdly) / tot_ytdly, 4) if tot_ytdly else None,
        "com_ytd_actual_total": round(float(tot_ytd), 2),
        "com_ytd_ly_total": round(float(tot_ytdly), 2),
        "trend_total": round(trend_total, 2), "gap_total": round(gap, 2),
        "gap_pct_total": round(gap / fcst_total, 4) if fcst_total else None,
    }
    high = [row["cat_desc"] for row in assigned if row["risk"] == "Alto"]
    insights = [
        f"<strong>[FCST consolidado] {area} suma Abarrotes + 6 equipos:</strong> ${fcst_total/1e6:.1f}M target vs ${ly_total/1e6:.1f}M LY.",
        f"<strong>[Riesgo] La tendencia YTD estima ${trend_total/1e6:.1f}M</strong>, con gap de ${abs(gap)/1e6:.1f}M vs target.",
        f"<strong>[Concentracion] Riesgo Alto:</strong> {', '.join(high) if high else 'ninguna categoria con FCST asignado'}.",
        f"<strong>[Cobertura]</strong> {len(assigned)} categorias con FCST; {len(categories) - len(assigned)} sin FCST asignado quedan visibles, fuera del target.",
    ]
    eventos = []
    for key, label, ty_col, ly_col, start, end in [
        ("fin_irresistible", "Fin irresistible", "Com_Pesos_NOV_CJ", "Com_Pesos_NOV_CJ_LY", "2026-11-03", "2026-11-18"),
        ("cupon_10", "Cupón 10%", "Com_Pesos_NOV_CP", "Com_Pesos_NOV_CP_LY", "2026-11-24", "2026-11-29"),
        ("total_mes", "Total noviembre", "Com_Pesos_NOV_TOTAL", "Com_Pesos_NOV_TOTAL_LY", "2026-11-01", "2026-11-30"),
    ]:
        ty = float(frame[ty_col].sum()) if ty_col in frame else 0.0
        ly_event = float(frame[ly_col].sum()) if ly_col in frame else 0.0
        grouped = frame.groupby(["Cat_Nbr", "Cat_Desc", "Sub_Cat_Desc"])[[ty_col, ly_col]].sum().reset_index() if ty_col in frame else pd.DataFrame()
        rows = []
        for _, vals in grouped.sort_values(ty_col, ascending=False).head(300).iterrows():
            sub = frame[(frame["Cat_Nbr"] == vals["Cat_Nbr"]) &
                        (frame["Cat_Desc"] == vals["Cat_Desc"]) &
                        (frame["Sub_Cat_Desc"] == vals["Sub_Cat_Desc"])].nlargest(5, ty_col)
            rows.append({"cat_nbr": int(vals["Cat_Nbr"]), "cat_desc": vals["Cat_Desc"],
                         "sub_cat_desc": vals["Sub_Cat_Desc"],
                         "venta_ty": round(float(vals[ty_col]), 2), "venta_ly": round(float(vals[ly_col]), 2),
                         "crecimiento": round((float(vals[ty_col]) - float(vals[ly_col])) / float(vals[ly_col]), 4) if vals[ly_col] else None,
                         "items": [{"item_nbr": int(item.Item_Nbr), "item_desc": str(item.Item_Desc_1),
                                    "venta_ty": round(float(getattr(item, ty_col)), 2),
                                    "venta_ly": round(float(getattr(item, ly_col)), 2)}
                                   for item in sub.itertuples()]})
        eventos.append({"key": key, "label": label, "fecha_ini": start, "fecha_fin": end,
                        "venta_ty": round(ty, 2), "venta_ly": round(ly_event, 2),
                        "crecimiento": round((ty - ly_event) / ly_event, 4) if ly_event else None,
                        "categorias": rows})
    return {"kpis": kpis, "categorias": categories, "insights_top": insights, "eventos_noviembre": eventos}


if len(sys.argv) != 2 or sys.argv[1] != "total_departamentos":
    raise SystemExit("Uso: python finalize_total_fcst.py total_departamentos")
out_dir = team_dir("total_departamentos")
root = pathlib.Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc")
team_path = find_fcst_file(root, "FCST DIC 2026 VF.xlsx")
abar_path = team_path
fcst = read_abarrotes_fcst(abar_path)
for key, sheet in TEAM_SHEETS.items():
    fcst.update(read_team_fcst(team_path, sheet, TEAMS[key]["cat_nbrs"]))
full = pd.read_csv(out_dir / "merged_full.csv", low_memory=False)
for column in ("Com_Pesos_NOV_CJ", "Com_Pesos_NOV_CJ_LY", "Com_Pesos_NOV_CP", "Com_Pesos_NOV_CP_LY", "Com_Pesos_NOV_TOTAL", "Com_Pesos_NOV_TOTAL_LY"):
    if column not in full:
        full[column] = 0.0
data = {
    "disponible": True, "generated_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
    "area": get_team_cfg("total_departamentos")["area"],
    "todos": build("", full, fcst, "Total Departamentos"),
    "sin_baja": build("_sin_baja", full, fcst, "Total Departamentos"),
}
with (out_dir / "oct_data.json").open("w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False, indent=2)
# build_dashboard conserva el contrato histórico sept_data.json.
with (out_dir / "sept_data.json").open("w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False, indent=2)
print("[total_departamentos] FCST consolidado:", json.dumps(data["todos"]["kpis"], ensure_ascii=False))
print("[total_departamentos] Categorias:", len(data["todos"]["categorias"]))
