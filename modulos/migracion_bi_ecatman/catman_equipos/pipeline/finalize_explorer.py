# -*- coding: utf-8 -*-
"""finalize_explorer.py generico -- explorer_data.json (Tab 2) para
cualquier equipo. Uso: python finalize_explorer.py <team_key>
"""
import sys
import pathlib
import pandas as pd
import json

from _common import team_dir, get_team_cfg
from price_history import load_price_history

team_key = sys.argv[1]
get_team_cfg(team_key)
out_dir = team_dir(team_key)

full = pd.read_csv(out_dir / 'merged_full.csv', low_memory=False)

if team_key == 'total_departamentos':
    # Compacto a proposito: conserva todos los 155k items y las metricas
    # que el usuario ve/filtra, pero evita incrustar columnas tecnicas o
    # LY ocultas que inflan el HTML y bloquean Puppy Pages (>50 MB).
    COLUMNS = [
        'Item_Nbr', 'Item_Desc_1', 'Cat_Desc', 'Sub_Cat_Desc', 'Proveedor',
        'Tipo', 'Status', 'Semaforo_OH', 'Top_L7D_Cat', 'Inv_Pzas_Total',
        'Inv_MXN_Total', 'Club_con_Inventario', 'Precio_Venta', 'Costo_Unit',
        'Impresiones_Adobe', 'Piso_Pzas_YTD', 'Piso_Pesos_YTD',
        'Com_Pzas_YTD', 'Com_Pesos_YTD', 'Crecimiento_Piso_Pesos_YTD',
        'Crecimiento_Com_Pesos_YTD', 'Share_Com_YTD', 'Piso_Pzas_MTD',
        'Piso_Pesos_MTD', 'Com_Pzas_MTD', 'Com_Pesos_MTD',
        'Crecimiento_Piso_Pesos_MTD', 'Crecimiento_Com_Pesos_MTD',
        'Share_Com_MTD', 'Piso_Pzas_L7D', 'Piso_Pesos_L7D', 'Com_Pzas_L7D',
        'Com_Pesos_L7D', 'Crecimiento_Piso_Pesos_L7D',
        'Crecimiento_Com_Pesos_L7D', 'Share_Com_L7D',
        'Piso_Pesos_YTDLY', 'Com_Pesos_YTDLY', 'Piso_Pesos_MTDLY', 'Com_Pesos_MTDLY', 'Piso_Pesos_L7DLY', 'Com_Pesos_L7DLY',
        'Margen_Inicial_Retail_YTD', 'Margen_Inicial_Costo_YTD', 'Margen_Inicial_Pct_YTD', 'Margen_Sostenido_Retail_YTD', 'Margen_Sostenido_Costo_YTD', 'Margen_Sostenido_Pct_YTD',
        'Margen_Inicial_Retail_MTD', 'Margen_Inicial_Costo_MTD', 'Margen_Inicial_Pct_MTD', 'Margen_Sostenido_Retail_MTD', 'Margen_Sostenido_Costo_MTD', 'Margen_Sostenido_Pct_MTD',
        'Margen_Inicial_Retail_L7D', 'Margen_Inicial_Costo_L7D', 'Margen_Inicial_Pct_L7D', 'Margen_Sostenido_Retail_L7D', 'Margen_Sostenido_Costo_L7D', 'Margen_Sostenido_Pct_L7D',
        'Diferenciador_Venta_MTD', 'Diferenciador_Venta_L7D',
        'Piezas_Orden_Com_MTD', 'Tipo_Socio_Estimado',
        # Quarter 2026: anexados al final del explorador.
        'Piso_Pzas_Q1_2026', 'Piso_Pesos_Q1_2026', 'Com_Pzas_Q1_2026', 'Com_Pesos_Q1_2026',
        'Piso_Pzas_Q2_2026', 'Piso_Pesos_Q2_2026', 'Com_Pzas_Q2_2026', 'Com_Pesos_Q2_2026',
        'Piso_Pzas_Q3_2026', 'Piso_Pesos_Q3_2026', 'Com_Pzas_Q3_2026', 'Com_Pesos_Q3_2026',
        'Piso_Pzas_Q4_2026', 'Piso_Pesos_Q4_2026', 'Com_Pzas_Q4_2026', 'Com_Pesos_Q4_2026',
    ]
else:
    COLUMNS = [
        'Item_Nbr', 'Item_Nbr_Raw', 'UPC', 'Item_Desc_1', 'Cat_Desc', 'Sub_Cat_Desc', 'Proveedor',
        'Tipo', 'Status', 'Semaforo_OH', 'Top_L7D_Cat',
        'Inv_Pzas_Total', 'Inv_MXN_Total', 'Club_con_Inventario', 'Precio_Venta', 'Costo_Unit',
        'Inventario_DSV', 'DSV_Proveedor', 'DSV_Costo',
        'Impresiones_Adobe',
        'Piso_Pzas_YTD', 'Piso_Pesos_YTD', 'Com_Pzas_YTD', 'Com_Pesos_YTD',
        'Crecimiento_Piso_Pesos_YTD', 'Crecimiento_Com_Pesos_YTD', 'Share_Com_YTD',
        'Piso_Pzas_MTD', 'Piso_Pesos_MTD', 'Com_Pzas_MTD', 'Com_Pesos_MTD',
        'Crecimiento_Piso_Pesos_MTD', 'Crecimiento_Com_Pesos_MTD', 'Share_Com_MTD',
        'Piso_Pzas_L7D', 'Piso_Pesos_L7D', 'Com_Pzas_L7D', 'Com_Pesos_L7D',
        'Crecimiento_Piso_Pesos_L7D', 'Crecimiento_Com_Pesos_L7D', 'Share_Com_L7D',
        'Piso_Pesos_YTD2YS', 'Com_Pesos_YTD2YS', 'Crecimiento_Piso_Pesos_YTD2YS',
        'Crecimiento_Com_Pesos_YTD2YS', 'Piso_Pesos_MTD2YS', 'Com_Pesos_MTD2YS',
        'Crecimiento_Piso_Pesos_MTD2YS', 'Crecimiento_Com_Pesos_MTD2YS',
        'Piso_Pesos_L7D2YS', 'Com_Pesos_L7D2YS',
        'Crecimiento_Piso_Pesos_L7D2YS', 'Crecimiento_Com_Pesos_L7D2YS',

        'Piso_Pesos_YTD2YS', 'Com_Pesos_YTD2YS', 'Crecimiento_Piso_Pesos_YTD2YS',
        'Crecimiento_Com_Pesos_YTD2YS', 'Piso_Pesos_MTD2YS', 'Com_Pesos_MTD2YS',
        'Crecimiento_Piso_Pesos_MTD2YS', 'Crecimiento_Com_Pesos_MTD2YS',
        'Piso_Pesos_L7D2YS', 'Com_Pesos_L7D2YS',
        'Crecimiento_Piso_Pesos_L7D2YS', 'Crecimiento_Com_Pesos_L7D2YS',

        'Diferenciador_Venta_MTD', 'Diferenciador_Venta_L7D',
        'Piezas_Orden_Com_MTD', 'Tipo_Socio_Estimado',
        'Margen_Inicial_Retail_YTD', 'Margen_Inicial_Costo_YTD', 'Margen_Inicial_Pct_YTD', 'Margen_Sostenido_Retail_YTD', 'Margen_Sostenido_Costo_YTD', 'Margen_Sostenido_Pct_YTD',
        'Margen_Inicial_Retail_MTD', 'Margen_Inicial_Costo_MTD', 'Margen_Inicial_Pct_MTD', 'Margen_Sostenido_Retail_MTD', 'Margen_Sostenido_Costo_MTD', 'Margen_Sostenido_Pct_MTD',
        'Margen_Inicial_Retail_L7D', 'Margen_Inicial_Costo_L7D', 'Margen_Inicial_Pct_L7D', 'Margen_Sostenido_Retail_L7D', 'Margen_Sostenido_Costo_L7D', 'Margen_Sostenido_Pct_L7D', 'Piso_Pesos_YTDLY', 'Com_Pesos_YTDLY',
        'Piso_Pesos_MTDLY', 'Com_Pesos_MTDLY',
        'Piso_Pesos_L7DLY', 'Com_Pesos_L7DLY',
        # Quarter 2026: anexados al final del explorador.
        'Piso_Pzas_Q1_2026', 'Piso_Pesos_Q1_2026', 'Com_Pzas_Q1_2026', 'Com_Pesos_Q1_2026',
        'Piso_Pzas_Q2_2026', 'Piso_Pesos_Q2_2026', 'Com_Pzas_Q2_2026', 'Com_Pesos_Q2_2026',
        'Piso_Pzas_Q3_2026', 'Piso_Pesos_Q3_2026', 'Com_Pzas_Q3_2026', 'Com_Pesos_Q3_2026',
        'Piso_Pzas_Q4_2026', 'Piso_Pesos_Q4_2026', 'Com_Pzas_Q4_2026', 'Com_Pesos_Q4_2026',
    ]

# Diferenciadores: crecimiento porcentual en pesos contra LY, no venta absoluta.
# La segmentacion de socio usa piezas por orden .com MTD contra el promedio
# ponderado del universo del tablero.
for periodo in ('MTD', 'L7D'):
    com_growth = full[f'Crecimiento_Com_Pesos_{periodo}']
    piso_growth = full[f'Crecimiento_Piso_Pesos_{periodo}']
    full[f'Diferenciador_Venta_{periodo}'] = 'Sin crecimiento comparable'
    full.loc[com_growth > piso_growth, f'Diferenciador_Venta_{periodo}'] = 'Mejor crecimiento .com'
    full.loc[piso_growth > com_growth, f'Diferenciador_Venta_{periodo}'] = 'Mejor crecimiento piso'

ordenes = full['Ordenes_Com_MTD'].fillna(0)
piezas = full['Com_Pzas_MTD'].fillna(0)
promedio_piezas_orden = piezas.sum() / ordenes.sum() if ordenes.sum() else None
full['Piezas_Orden_Com_MTD'] = (piezas / ordenes.replace(0, pd.NA)).astype('Float64')
full['Tipo_Socio_Estimado'] = 'Socio individual'
if promedio_piezas_orden is not None:
    full.loc[full['Piezas_Orden_Com_MTD'] > promedio_piezas_orden, 'Tipo_Socio_Estimado'] = 'Socio de negocio'

COLUMNS = [c for c in COLUMNS if c in full.columns]


HIDDEN_FIELDS = [c for c in [
    'Item_Nbr_Raw', 'UPC',
    'Piso_Pesos_YTDLY', 'Com_Pesos_YTDLY',
    'Piso_Pesos_MTDLY', 'Com_Pesos_MTDLY',
    'Piso_Pesos_L7DLY', 'Com_Pesos_L7DLY',
    'Diferenciador_Venta_MTD', 'Diferenciador_Venta_L7D', 'Piezas_Orden_Com_MTD', 'Tipo_Socio_Estimado',
] if c in COLUMNS]

FILTER_FIELDS = ['Cat_Desc', 'Sub_Cat_Desc', 'Proveedor', 'Tipo', 'Status', 'Semaforo_OH']

NUMERIC_FIELDS = [c for c in [
    'Top_L7D_Cat', 'Inv_Pzas_Total', 'Inv_MXN_Total', 'Club_con_Inventario', 'Precio_Venta', 'Costo_Unit',
    'Inventario_DSV', 'DSV_Costo', 'Impresiones_Adobe',
    'Piso_Pzas_YTD', 'Piso_Pesos_YTD', 'Com_Pzas_YTD', 'Com_Pesos_YTD',
    'Crecimiento_Piso_Pesos_YTD', 'Crecimiento_Com_Pesos_YTD', 'Share_Com_YTD',
    'Piso_Pzas_MTD', 'Piso_Pesos_MTD', 'Com_Pzas_MTD', 'Com_Pesos_MTD',
    'Crecimiento_Piso_Pesos_MTD', 'Crecimiento_Com_Pesos_MTD', 'Share_Com_MTD',
    'Piso_Pzas_L7D', 'Piso_Pesos_L7D', 'Com_Pzas_L7D', 'Com_Pesos_L7D',
    'Crecimiento_Piso_Pesos_L7D', 'Crecimiento_Com_Pesos_L7D', 'Share_Com_L7D',
    'Piso_Pesos_YTD2YS', 'Com_Pesos_YTD2YS', 'Crecimiento_Piso_Pesos_YTD2YS',
    'Crecimiento_Com_Pesos_YTD2YS', 'Piso_Pesos_MTD2YS', 'Com_Pesos_MTD2YS',
    'Crecimiento_Piso_Pesos_MTD2YS', 'Crecimiento_Com_Pesos_MTD2YS',
    'Piso_Pesos_L7D2YS', 'Com_Pesos_L7D2YS', 'Crecimiento_Piso_Pesos_L7D2YS',
    'Crecimiento_Com_Pesos_L7D2YS',
    'Piezas_Orden_Com_MTD',
    'Margen_Inicial_Retail_YTD', 'Margen_Inicial_Costo_YTD', 'Margen_Inicial_Pct_YTD', 'Margen_Sostenido_Retail_YTD', 'Margen_Sostenido_Costo_YTD', 'Margen_Sostenido_Pct_YTD',
    'Margen_Inicial_Retail_MTD', 'Margen_Inicial_Costo_MTD', 'Margen_Inicial_Pct_MTD', 'Margen_Sostenido_Retail_MTD', 'Margen_Sostenido_Costo_MTD', 'Margen_Sostenido_Pct_MTD',
    'Margen_Inicial_Retail_L7D', 'Margen_Inicial_Costo_L7D', 'Margen_Inicial_Pct_L7D', 'Margen_Sostenido_Retail_L7D', 'Margen_Sostenido_Costo_L7D', 'Margen_Sostenido_Pct_L7D',
    'Piso_Pzas_Q1_2026', 'Piso_Pesos_Q1_2026', 'Com_Pzas_Q1_2026', 'Com_Pesos_Q1_2026',
    'Piso_Pzas_Q2_2026', 'Piso_Pesos_Q2_2026', 'Com_Pzas_Q2_2026', 'Com_Pesos_Q2_2026',
    'Piso_Pzas_Q3_2026', 'Piso_Pesos_Q3_2026', 'Com_Pzas_Q3_2026', 'Com_Pesos_Q3_2026',
    'Piso_Pzas_Q4_2026', 'Piso_Pesos_Q4_2026', 'Com_Pzas_Q4_2026', 'Com_Pesos_Q4_2026',
] if c in COLUMNS]


def clean_value(v, col):
    if pd.isna(v):
        return None
    if col in NUMERIC_FIELDS or col in HIDDEN_FIELDS:
        try:
            return round(float(v), 4)
        except (TypeError, ValueError):
            return str(v)
    return str(v)


rows = [[clean_value(r[c], c) for c in COLUMNS] for _, r in full.iterrows()]

filter_options = {
    f: sorted([v for v in full[f].dropna().unique().tolist()])
    for f in FILTER_FIELDS
}

# Serie mensual compartida con la mini-app histórica. Se conserva como
# agregado del equipo para que Tab 2 pueda graficar .com y Brick/Piso con
# ejes independientes y barras de crecimiento. Si el parquet no está
# disponible, la UI muestra el bloqueo en vez de inventar meses.
monthly_trend = []
monthly_warning = None
try:
    parquet_path = pathlib.Path(__file__).resolve().parents[1] / 'historico_app' / 'historico_mensual_combined.parquet'
    hist = pd.read_parquet(parquet_path)
    cats = set(get_team_cfg(team_key).get('cat_nbrs', []))
    hist = hist[hist['CAT_NBR'].isin(cats)]
    grouped = hist.groupby(['Anio', 'Mes'], as_index=False).agg(
        com=('Venta_Pesos_Com', 'sum'), piso=('Venta_Pesos_Fisico', 'sum'),
        units_com=('Venta_Pzas_Com', 'sum'), units_piso=('Venta_Pzas_Fisico', 'sum'))
    for _, row in grouped.sort_values(['Anio', 'Mes']).iterrows():
        monthly_trend.append({
            'label': f"{int(row['Anio'])}-{int(row['Mes']):02d}",
            'com': round(float(row['com'] or 0), 2),
            'piso': round(float(row['piso'] or 0), 2),
            'units_com': round(float(row['units_com'] or 0), 2),
            'units_piso': round(float(row['units_piso'] or 0), 2),
        })

    # Diciembre debe ser comparable MTD contra LY MTD, no TY parcial contra
    # diciembre LY completo. Los campos MTD/MTDLY vienen del mismo BQ que
    # alimenta el explorador y respetan el corte de la corrida.
    mtd_columns = {
        'com': ('Com_Pesos_MTD', 'Com_Pesos_MTDLY'),
        'piso': ('Piso_Pesos_MTD', 'Piso_Pesos_MTDLY'),
        'units_com': ('Com_Pzas_MTD', None),
        'units_piso': ('Piso_Pzas_MTD', None),
    }
    if all(current in full.columns for current, _ in mtd_columns.values() if current):
        dec_ty = {key: float(full[current].fillna(0).sum()) for key, (current, _) in mtd_columns.items()}
        dec_ly = {
            key: float(full[ly].fillna(0).sum()) if ly and ly in full.columns else None
            for key, (_, ly) in mtd_columns.items()
        }
        by_label = {record['label']: record for record in monthly_trend}
        for label, values in (('2026-12', dec_ty), ('2025-12', dec_ly)):
            record = by_label.get(label)
            if record is None:
                record = {'label': label}
                monthly_trend.append(record)
            for key, value in values.items():
                record[key] = round(value, 2) if value is not None else None
            record['is_mtd'] = True
        monthly_trend.sort(key=lambda record: record['label'])
except Exception as exc:
    monthly_warning = str(exc)

price_history = load_price_history(item_nbrs=full['Item_Nbr'].dropna().tolist())
data = {
    "columns": COLUMNS,
    "filter_fields": FILTER_FIELDS,
    "numeric_fields": NUMERIC_FIELDS,
    "hidden_fields": HIDDEN_FIELDS,
    "filter_options": filter_options,
    "monthly_trend": monthly_trend,
    "monthly_warning": monthly_warning,
    "price_history": price_history,
    "promedio_piezas_orden_com_mtd": (round(float(promedio_piezas_orden), 4) if promedio_piezas_orden is not None else None),
    "rows": rows,
}

with open(out_dir / 'explorer_data.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False)

print(f"[{team_key}] Filas exportadas:", len(rows))
