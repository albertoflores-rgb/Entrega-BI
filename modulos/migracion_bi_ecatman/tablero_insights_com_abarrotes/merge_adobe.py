# -*- coding: utf-8 -*-
"""Integra el snapshot Adobe agregado por item al dataset del Explorador BQ.

El CSV Adobe se calcula aparte para no volver a escanear la vista cruda durante
cada build. Este paso sólo hace un merge local, conservando el universo BQ.
"""
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent
MERGED = BASE / "merged_full.csv"
ADOBE = BASE / "adobe_funnel_item_periods.csv"
OUTPUT = BASE / "merged_full.csv"

adobe = pd.read_csv(ADOBE)
required = {"Item_Nbr", "impressions_search_ytd", "atc_pct_ytd", "bounce_rate_ytd"}
missing = required - set(adobe.columns)
if missing:
    raise ValueError(f"CSV Adobe incompleto; faltan columnas: {sorted(missing)}")

base = pd.read_csv(MERGED)
base["Item_Nbr"] = pd.to_numeric(base["Item_Nbr"], errors="coerce").astype("Int64")
adobe["Item_Nbr"] = pd.to_numeric(adobe["Item_Nbr"], errors="coerce").astype("Int64")
adobe = adobe.drop_duplicates("Item_Nbr", keep="last")

adobe_columns = [c for c in adobe.columns if c != "Item_Nbr"]
base = base.drop(columns=[c for c in adobe_columns if c in base.columns], errors="ignore")
merged = base.merge(adobe, on="Item_Nbr", how="left", validate="one_to_one")
merged.to_csv(OUTPUT, index=False, encoding="utf-8-sig")

matched = int(merged["impressions_search_ytd"].notna().sum())
print(f"Adobe integrado localmente: {matched:,}/{len(merged):,} items con datos")
print(f"Columnas Adobe integradas: {len(adobe_columns)}")
