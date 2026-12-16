"""Integra margen inicial/sostenido diario al merged_full de un tablero.

El CSV de margen proviene de query_margen_inicial_sostenido_diario_template.sql.
Se agregan métricas por Item_Nbr para YTD, MTD y L7D sin recalcular ni
promediar porcentajes: los porcentajes se derivan de los totales monetarios.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


PERIODS = {
    "YTD": ("01-01", None),
    "MTD": ("month_start", None),
    "L7D": ("l7d_start", None),
}


def period_mask(dates: pd.Series, period: str, today: pd.Timestamp) -> pd.Series:
    yesterday = today - pd.Timedelta(days=1)
    if period == "YTD":
        start = pd.Timestamp(year=yesterday.year, month=1, day=1)
    elif period == "MTD":
        start = yesterday.replace(day=1)
    else:
        start = yesterday - pd.Timedelta(days=6)
    return dates.between(start, yesterday)


def aggregate_margin(margin: pd.DataFrame, period: str, today: pd.Timestamp) -> pd.DataFrame:
    frame = margin.loc[period_mask(margin["Fecha"], period, today)].copy()
    grouped = frame.groupby("ITEM_NBR", as_index=False).agg(
        inicial_retail=("Netships_Retail_x_Pzas", "sum"),
        inicial_costo=("Netships_Costo_x_Pzas", "sum"),
        mumd_delta=("MUMD_Retail_Delta", "sum"),
    )
    suffix = f"_{period}"
    grouped[f"Margen_Inicial_Retail{suffix}"] = grouped["inicial_retail"] - grouped["inicial_costo"]
    grouped[f"Margen_Inicial_Costo{suffix}"] = grouped["inicial_costo"]
    grouped[f"Margen_Inicial_Pct{suffix}"] = (
        grouped[f"Margen_Inicial_Retail{suffix}"]
        .div(grouped["inicial_retail"].where(grouped["inicial_retail"] != 0))
    )
    # MUMD_Retail_Delta representa el ajuste de margen sostenido respecto al
    # margen inicial; el porcentaje conserva el retail netships como base.
    grouped[f"Margen_Sostenido_Retail{suffix}"] = (
        grouped[f"Margen_Inicial_Retail{suffix}"] + grouped["mumd_delta"]
    )
    grouped[f"Margen_Sostenido_Pct{suffix}"] = (
        grouped[f"Margen_Sostenido_Retail{suffix}"]
        .div(grouped["inicial_retail"].where(grouped["inicial_retail"] != 0))
    )
    output = grouped[[
        "ITEM_NBR",
        f"Margen_Inicial_Retail{suffix}", f"Margen_Inicial_Costo{suffix}",
        f"Margen_Inicial_Pct{suffix}", f"Margen_Sostenido_Retail{suffix}",
        f"Margen_Sostenido_Pct{suffix}",
    ]].copy()
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--margin-csv", type=Path, required=True)
    args = parser.parse_args()

    merged_path = args.output_dir / "merged_full.csv"
    merged = pd.read_csv(merged_path, low_memory=False)
    margin = pd.read_csv(args.margin_csv, low_memory=False)
    margin["Fecha"] = pd.to_datetime(margin["Fecha"], errors="coerce")
    margin["ITEM_NBR"] = pd.to_numeric(margin["ITEM_NBR"], errors="coerce")
    merged["Item_Nbr"] = pd.to_numeric(merged["Item_Nbr"], errors="coerce")
    margin = margin.dropna(subset=["Fecha", "ITEM_NBR"])

    # Reemplaza columnas generadas previamente para evitar sufijos _x/_y.
    margin_columns = [c for c in merged.columns if c.startswith("Margen_")]
    merged = merged.drop(columns=margin_columns, errors="ignore")
    today = pd.Timestamp.today().normalize()
    for period in PERIODS:
        metrics = aggregate_margin(margin, period, today)
        merged = merged.merge(metrics, left_on="Item_Nbr", right_on="ITEM_NBR", how="left")
        merged = merged.drop(columns=["ITEM_NBR"])

    merged.to_csv(merged_path, index=False)

    # Refresca los rollups de categoría después de integrar margen. Esto
    # mantiene build_merge independiente del paso de margen (el CSV fuente
    # se une deliberadamente después) y evita promediar porcentajes.
    for suffix in ('', '_sin_baja'):
        cat_path = args.output_dir / f'cat_agg{suffix}.csv'
        if not cat_path.exists():
            continue
        frame = merged if not suffix else merged[merged['Status'] != 'D']
        grouped = frame.groupby(['Cat_Nbr', 'Cat_Desc'], as_index=False).agg({
            **{f'Margen_Sostenido_Retail_{p}': 'sum' for p in PERIODS},
            **{f'Margen_Inicial_Retail_{p}': 'sum' for p in PERIODS},
            **{f'Margen_Inicial_Costo_{p}': 'sum' for p in PERIODS},
        })
        cat = pd.read_csv(cat_path)
        cat = cat.drop(columns=[c for c in cat.columns if c.startswith('Margen_')], errors='ignore')
        for period in PERIODS:
            base = grouped[f'Margen_Inicial_Retail_{period}']
            sustained = grouped[f'Margen_Sostenido_Retail_{period}']
            grouped[f'Margen_Sostenido_Pct_{period}'] = sustained.div(base.where(base != 0))
        cat = cat.merge(grouped, on=['Cat_Nbr', 'Cat_Desc'], how='left')
        cat.to_csv(cat_path, index=False, encoding='utf-8-sig')

    print(f"[OK] Margen integrado en {merged_path}: {len(merged):,} items")
    print("[OK] Periodos calculados: YTD, MTD, L7D")


if __name__ == "__main__":
    main()
