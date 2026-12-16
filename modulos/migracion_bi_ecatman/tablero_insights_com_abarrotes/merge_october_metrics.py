"""Enriquece Abarrotes con los cortes de diciembre del query consolidado.

El query standalone histórico de Abarrotes no traía las columnas DEC. El
query consolidado W6 sí las calcula para el mismo universo; reutilizamos ese
resultado para evitar un segundo escaneo BQ y mantener una única fuente de
verdad para los cortes diciembre.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW_ABARROTES = ROOT / "raw_bq_item_total.csv"
RAW_TOTAL = ROOT.parent / "catman_equipos" / "raw_bq_item_total_total_departamentos.csv"
DEC_COLUMNS = [
    "Com_Pesos_DEC_CJ", "Com_Pesos_DEC_CJ_LY",
    "Com_Pesos_DEC_CP", "Com_Pesos_DEC_CP_LY",
    "Com_Pesos_DEC_TOTAL", "Com_Pesos_DEC_TOTAL_LY",
    "Piso_Pesos_DEC_CJ", "Piso_Pesos_DEC_CJ_LY",
    "Piso_Pesos_DEC_CP", "Piso_Pesos_DEC_CP_LY",
    "Piso_Pesos_DEC_TOTAL", "Piso_Pesos_DEC_TOTAL_LY",
]


def main() -> None:
    if not RAW_ABARROTES.exists() or not RAW_TOTAL.exists():
        raise SystemExit("Faltan raw_bq_item_total.csv o el CSV consolidado W6")
    base = pd.read_csv(RAW_ABARROTES, low_memory=False)
    source = pd.read_csv(RAW_TOTAL, usecols=["Item_Nbr", *DEC_COLUMNS], low_memory=False)
    source["Item_Nbr"] = pd.to_numeric(source["Item_Nbr"], errors="coerce").astype("Int64")
    base["Item_Nbr"] = pd.to_numeric(base["Item_Nbr"], errors="coerce").astype("Int64")
    source = source.drop_duplicates("Item_Nbr")
    base = base.drop(columns=DEC_COLUMNS, errors="ignore").merge(source, on="Item_Nbr", how="left")
    base[DEC_COLUMNS] = base[DEC_COLUMNS].fillna(0.0)
    base.to_csv(RAW_ABARROTES, index=False)
    print(f"[OK] Cortes diciembre integrados en {RAW_ABARROTES}: {len(base):,} items")
    print(f"[OK] Venta DEC total TY: ${base['Com_Pesos_DEC_TOTAL'].sum():,.2f}")


if __name__ == "__main__":
    main()
