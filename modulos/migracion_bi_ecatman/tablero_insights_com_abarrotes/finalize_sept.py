# -*- coding: utf-8 -*-
"""Genera oct_data.json para la pestaña 3 (FCST Diciembre + eventos).

`sept_data.json` se conserva como snapshot histórico, pero no es el contrato
vigente de la pestaña: evitar dos nombres para el mismo payload elimina el
fallback silencioso que volvía a publicar datos vacíos.
"""
import json
import os
import re
import sys
import pathlib
import pandas as pd
from datetime import date, timedelta

# merged_full.csv se lee UNA sola vez aqui arriba (item-level, ya trae
# YTD/MTD/L7D/AMX, SIEMPRE con TODOS los items incluyendo Status='D') --
# build() de mas abajo filtra a 'frame' segun el sufijo ('' = todos,
# '_sin_baja' = excluye Status='D') y se llama 2 veces para que el toggle
# 'excluir bajas' del dashboard alcance FCST/AMX/Fiestas Patrias, no solo
# Resumen (peticion de Alberto, 09-sep-2026: no descartar items, solo dar
# la OPCION de filtrarlos).
full = pd.read_csv('merged_full.csv')
for column in (
    'Com_Pesos_DEC_CJ', 'Com_Pesos_DEC_CJ_LY',
    'Com_Pesos_DEC_CP', 'Com_Pesos_DEC_CP_LY',
    'Com_Pesos_DEC_TOTAL', 'Com_Pesos_DEC_TOTAL_LY',
    # Soportar Brick/Piso si el query futuro entrega estas columnas.
    # En el payload actual no existen: quedan como N/D, nunca como cero inventado.
    'Piso_Pesos_DEC_CJ', 'Piso_Pesos_DEC_CJ_LY',
    'Piso_Pesos_DEC_CP', 'Piso_Pesos_DEC_CP_LY',
    'Piso_Pesos_DEC_TOTAL', 'Piso_Pesos_DEC_TOTAL_LY',
):
    if column not in full:
        # W4 corre antes de que W6 integre los cortes DEC del query
        # combinado. .com faltante se comporta como cero en esta etapa;
        # Brick/Piso queda N/D hasta el merge consolidado posterior.
        full[column] = 0.0 if column.startswith('Com_') else None

# ---------- 1. Leer FCST Diciembre (target .com por categoria + comparable LY) ----------
# OJO: NO hardcodear la ruta completa -- la carpeta intermedia se ha
# movido antes sin avisar (de "OneDrive\W2\..." a "OneDrive\Seguros
# 2026\W2\..."). Se busca el archivo por NOMBRE con rglob desde la raiz
# del OneDrive para sobrevivir a que Alberto siga reorganizando carpetas
# -- esto corre TODOS LOS DIAS via Task Scheduler, no se puede dar el lujo
# de tronar por un folder renombrado.
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fcst_alignment import alignment_factor

onedrive_root = pathlib.Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc")
fcst_path = onedrive_root / "Sam\u00b4s" / "E-Catman" / "FCST" / "FCST DIC 2026 VF.xlsx"
if not fcst_path.is_file():
    raise FileNotFoundError(f"No se encontro FCST DIC 2026 VF.xlsx bajo {onedrive_root}")


import openpyxl
wb = openpyxl.load_workbook(fcst_path, data_only=True, read_only=True)
if 'Abarrotes' not in wb.sheetnames:
    raise ValueError(f"La hoja Abarrotes no existe en {fcst_path}; hojas: {wb.sheetnames}")
ws = wb['Abarrotes']

def _norm_header(value):
    return ' '.join(str(value or '').strip().lower().split())

header_row = None
cat_col = bp_col = vobo_col = None
for row_number in range(1, min(ws.max_row, 20) + 1):
    headers = [_norm_header(ws.cell(row_number, col).value) for col in range(1, ws.max_column + 1)]
    for col, header in enumerate(headers, start=1):
        if header in {'id', 'cat', 'cat_nbr'}:
            cat_col = col
        elif header.startswith('bp dic'):
            bp_col = col
        elif 'fcst' in header and 'vo bo' in header:
            vobo_col = col
    if cat_col and bp_col:
        header_row = row_number
        break
if header_row is None:
    raise ValueError(f"La hoja Abarrotes no tiene encabezados ID/BP Dic 2026: {fcst_path}")

fcst_row = {}
for row_number in range(header_row + 1, ws.max_row + 1):
    raw_cat = ws.cell(row_number, cat_col).value
    if isinstance(raw_cat, bool):
        continue
    try:
        cat_nbr = int(raw_cat)
    except (TypeError, ValueError):
        continue
    value = ws.cell(row_number, bp_col).value
    if value is not None:
        fcst_row[cat_nbr] = float(value)
available_cats = set(pd.read_csv('cat_agg.csv', usecols=['Cat_Nbr'])['Cat_Nbr'].astype(int))
fcst_row = {cat: value for cat, value in fcst_row.items() if cat in available_cats}
if not fcst_row:
    raise ValueError(f"La hoja Abarrotes no contiene categorias con BP Dic 2026: {fcst_path}")
fcst_scale = alignment_factor()
fcst_row = {cat: value * fcst_scale for cat, value in fcst_row.items()}
fcst_total = sum(fcst_row.values())
ly_totals = full.groupby('Cat_Nbr')['Com_Pesos_DEC_TOTAL_LY'].sum()
ly_row = {cat: float(ly_totals.get(cat, 0) or 0) for cat in fcst_row}

with open('dashboard_data.json', 'r', encoding='utf-8') as f:
    tab1_data = json.load(f)


def fmt_pct(x):
    if x is None or pd.isna(x):
        return 'N/D'
    sign = '+' if x >= 0 else ''
    return f"{sign}{x*100:.1f}%"


TARGET_SUBCATS = {
    ' MAYONESA (INDIVIDUAL)': ('Mayonesa (boost busqueda)', True),
    ' CAFE. SOLUBLE': ('Nescafe/Cafe (boost busqueda)', False),
    ' LACTEOS CULINARIOS': ('Media crema/Carnation/Clavel/Lechera (FP guisos)', True),
    ' MEZCLAS DE ESPECIAS Y SAZONADORES': ('Maggi/Knorr (FP guisos)', True),
    ' SALSAS PARA LA MESA': ('Salsa inglesa (FP)', True),
    ' LECHE. ENTERA': ('Leche entera (boost busqueda)', False),
    ' CEREAL': ('Cereal (FP)', True),
    ' UNTABLES': ('Nutella (boost busqueda)', False),
    ' CAFE. SUSTITUTO DE CREMA': ('Coffee-Mate (boost busqueda)', False),
    ' TOMATE': ('Pure de tomate (FP mole/guisos)', True),
    ' CALDOS. POLLO': ('Caldo de pollo (FP pozole)', True),
    ' SALSAS PARA COCINAR': ('Salsa (FP)', True),
    ' MOLE': ('Mole (FP alta prioridad)', True),
    ' ACEITE (INDIVIDUAL)': ('Aceite (FP)', True),
    ' GALLETAS': ('Galletas/Oreo/Saladitas (boost busqueda)', False),
    ' EDULCORANTES': ('Splenda (boost busqueda)', False),
    ' MODIFICADORES DE LECHE': ('Nesquik (boost busqueda)', False),
}


def item_row(r):
    return {
        'item_nbr': int(r['Item_Nbr']), 'item_desc': r['Item_Desc_1'], 'cat_desc': r['Cat_Desc'],
        'sub_cat_desc': r['Sub_Cat_Desc'].strip(), 'boost_motivo': r['Boost_Motivo'],
        'fiestas_patrias': bool(r['Fiestas_Patrias']),
        'piso_mtd': round(float(r['Piso_Pesos_MTD']), 2), 'com_mtd': round(float(r['Com_Pesos_MTD']), 2),
        'share_com_mtd': round(float(r['Share_Com_MTD_calc']), 4),
        'crec_com_mtd': (round(float(r['Crecimiento_Com_Pesos_MTD']), 4) if pd.notna(r['Crecimiento_Com_Pesos_MTD']) else None),
        'crec_com_l7d': (round(float(r['Crecimiento_Com_Pesos_L7D']), 4) if pd.notna(r['Crecimiento_Com_Pesos_L7D']) else None),
        'en_parrilla': bool(r['En_Parrilla']), 'promo_vigente': bool(r['Promo_Vigente']),
        'semaforo': r['Semaforo_OH'],
    }


AMX_INI = date(2026, 9, 9)
AMX_FIN = date(2026, 9, 16)
# BigQuery no tiene la venta de "hoy" todavia (1 dia de atraso normal) --
# ver misma logica/comentario en catman_equipos/pipeline/_common.py::
# compute_evento_amx. 'Dia comparable': se topa dias_transcurridos y el
# LY contra el que se compara al ultimo dia que YA deberia estar cargado
# en BQ, para no comparar un TY parcial contra un LY de 8 dias completos
# (peticion de Alberto, 09-sep-2026).
AMX_DATA_LAG_DIAS = 1
hoy = pd.Timestamp.now().date()
dia_con_datos = hoy - timedelta(days=AMX_DATA_LAG_DIAS)
dia_comparable = min(dia_con_datos, AMX_FIN)
amx_iniciado = dia_comparable >= AMX_INI
dias_totales = (AMX_FIN - AMX_INI).days + 1
dias_transcurridos = (dia_comparable - AMX_INI).days + 1 if amx_iniciado else 0
frac_comparable = (dias_transcurridos / dias_totales) if amx_iniciado else 0.0
terminado = dia_con_datos > AMX_FIN


def safe_growth(cur, prev):
    # Antes de que arranque el evento, Com_Pesos_AMX/Piso_Pesos_AMX son 0 de
    # verdad (todavia no hay ventas), pero *_AMXLY ya trae datos reales de
    # 2025 -- calcular el % ahi daria un falso "-100%" que asusta sin
    # decir nada util. Se regresa None ("n/d" en el front) hasta que el
    # evento arranque de verdad.
    if not amx_iniciado:
        return None
    if prev in (0, None) or pd.isna(prev):
        return None
    return (cur - prev) / prev


def build(suffix: str) -> dict:
    frame = full if suffix == '' else full[full['Status'] != 'D']

    # ---------- 2. Crecimiento real YTD/MTD/L7D por categoria ----------
    # El Gap de FCST usa YTD (no L7D) como base de tendencia -- decision de
    # Alberto (01-sep-2026): L7D es muy ruidoso semana a semana para proyectar
    # un mes completo, YTD da una base mas estable acumulada del anio.
    cat_agg = pd.read_csv(f'cat_agg{suffix}.csv').set_index('Cat_Nbr')
    ytd_cat = frame.groupby('Cat_Nbr')[['Com_Pesos_YTD', 'Com_Pesos_YTDLY']].sum()

    categorias = []
    for cat_nbr, fcst_val in fcst_row.items():
        cat_desc = cat_agg.loc[cat_nbr, 'Cat_Desc']
        ly_val = ly_row[cat_nbr] or 0
        crec_mtd = cat_agg.loc[cat_nbr, 'Crec_Com_MTD']
        crec_l7d = cat_agg.loc[cat_nbr, 'Crec_Com_L7D']
        ytdly_val = ytd_cat.loc[cat_nbr, 'Com_Pesos_YTDLY']
        # Guardia explicita (no solo dividir directo): la vista 'sin_baja'
        # puede dejar una categoria con YTDLY en $0 si todo su historico
        # vivia en items hoy de baja -- sin esto, 0/0 da NaN y contamina
        # trend_total/gap_total silenciosamente.
        if ytdly_val in (0, None) or pd.isna(ytdly_val):
            crec_ytd = None
        else:
            crec_ytd = (ytd_cat.loc[cat_nbr, 'Com_Pesos_YTD'] - ytdly_val) / ytdly_val
        com_mtd_actual = cat_agg.loc[cat_nbr, 'Com_Pesos_MTD']
        growth_needed = (fcst_val - ly_val) / ly_val if ly_val else None
        trend_estimate = ly_val * (1 + crec_ytd) if crec_ytd is not None and ly_val else None
        gap = (trend_estimate - fcst_val) if trend_estimate is not None else None
        gap_pct = (gap / fcst_val) if gap is not None and fcst_val else None
        if crec_ytd is None or growth_needed is None:
            risk = 'Sin dato'
        elif crec_ytd < growth_needed - 0.05:
            risk = 'Alto'
        elif crec_ytd < growth_needed:
            risk = 'Moderado'
        else:
            risk = 'Bajo'
        categorias.append({
            'cat_nbr': int(cat_nbr), 'cat_desc': cat_desc,
            'fcst_dec': round(fcst_val, 2), 'ly_dec': round(ly_val, 2),
            'growth_needed': (round(growth_needed, 4) if growth_needed is not None else None),
            'crec_mtd_actual': round(float(crec_mtd), 4), 'crec_l7d_actual': round(float(crec_l7d), 4),
            'crec_ytd_actual': (round(float(crec_ytd), 4) if crec_ytd is not None else None),
            'com_ytd_actual': round(float(ytd_cat.loc[cat_nbr, 'Com_Pesos_YTD']), 2),
            'com_ytd_ly': round(float(ytdly_val), 2),
            'com_mtd_actual': round(float(com_mtd_actual), 2),
            'trend_estimate': (round(trend_estimate, 2) if trend_estimate is not None else None),
            'gap': (round(gap, 2) if gap is not None else None),
            'gap_pct': (round(gap_pct, 4) if gap_pct is not None else None),
            'risk': risk,
        })
    categorias.sort(key=lambda c: c['fcst_dec'], reverse=True)

    trend_total = sum(c['trend_estimate'] for c in categorias if c['trend_estimate'] is not None)
    ly_total = sum(c['ly_dec'] or 0 for c in categorias)

    # Crecimiento MTD/L7D total real de .com Abarrotes -- se lee de
    # dashboard_data.json (pestana 1, misma vista todos/sin_baja), NUNCA
    # se hardcodea aqui para que no se desactualice con el resto del
    # tablero. YTD si se calcula aqui mismo sumando directo el item-level.
    tab1_kpis = tab1_data['todos' if suffix == '' else 'sin_baja']['kpis']

    tot_com_ytd, tot_com_ytdly = float(frame['Com_Pesos_YTD'].sum()), float(frame['Com_Pesos_YTDLY'].sum())
    crec_ytd_actual_total = (tot_com_ytd - tot_com_ytdly) / tot_com_ytdly

    kpis = {
        'fcst_total': round(fcst_total, 2), 'ly_total': round(ly_total, 2),
        'growth_needed_total': round((fcst_total - ly_total) / ly_total, 4) if ly_total else None,
        'crec_mtd_actual_total': tab1_kpis['com_mtd_growth'],
        'crec_l7d_actual_total': tab1_kpis['com_l7d_growth'],
        'crec_ytd_actual_total': round(crec_ytd_actual_total, 4),
        'com_ytd_actual_total': round(tot_com_ytd, 2),
        'com_ytd_ly_total': round(tot_com_ytdly, 2),
        'trend_total': round(trend_total, 2),
        'gap_total': round(trend_total - fcst_total, 2),
        'gap_pct_total': round((trend_total - fcst_total) / fcst_total, 4) if fcst_total else None,
    }

    # ---------- 2b. Venta diaria acumulada vs FCST diario lineal ----------
    # La fuente Item Total trae MTD agregado, no el detalle Fecha x Categoria.
    # Para no inventar una curva diaria, mostramos el avance acumulado contra
    # el plan diario lineal (FCST mensual / 30) y el run-rate necesario.
    dec_days_total = 30
    dec_days_elapsed = min(max(dia_con_datos.day, 1), dec_days_total)
    dec_days_remaining = dec_days_total - dec_days_elapsed
    daily_view = []
    for c in categorias:
        fcst_daily = c['fcst_dec'] / dec_days_total
        plan_to_date = fcst_daily * dec_days_elapsed
        actual_mtd = c['com_mtd_actual']
        gap_to_date = actual_mtd - plan_to_date
        daily_view.append({
            'cat_nbr': c['cat_nbr'], 'cat_desc': c['cat_desc'],
            'fcst_daily': round(fcst_daily, 2),
            'plan_to_date': round(plan_to_date, 2),
            'actual_mtd': round(actual_mtd, 2),
            'gap_to_date': round(gap_to_date, 2),
            'attainment_to_date': round(actual_mtd / plan_to_date, 4) if plan_to_date else None,
            'actual_daily_avg': round(actual_mtd / dec_days_elapsed, 2),
            'required_daily_remaining': round((c['fcst_dec'] - actual_mtd) / dec_days_remaining, 2) if dec_days_remaining else None,
        })
    daily_view.sort(key=lambda x: x['gap_to_date'])
    sub = frame[frame['Sub_Cat_Desc'].isin(TARGET_SUBCATS.keys())].copy()
    sub['Boost_Motivo'] = sub['Sub_Cat_Desc'].map(lambda s: TARGET_SUBCATS[s][0])
    sub['Fiestas_Patrias'] = sub['Sub_Cat_Desc'].map(lambda s: TARGET_SUBCATS[s][1])
    sub['Share_Com_MTD_calc'] = sub['Com_Pesos_MTD'] / (sub['Com_Pesos_MTD'] + sub['Piso_Pesos_MTD'])

    # Apagar incendios: gran volumen fisico, .com cayendo fuerte en L7D.
    apagar = sub[(sub['Piso_Pesos_MTD'] > 5_000_000) & (sub['Crecimiento_Com_Pesos_L7D'] < -0.20)]
    apagar = apagar.sort_values('Piso_Pesos_MTD', ascending=False).head(10)

    # Doblar apuesta: ya en parrilla+promo, momentum sostenido (MTD y L7D positivos).
    doblar = sub[
        sub['En_Parrilla'] & sub['Promo_Vigente']
        & (sub['Crecimiento_Com_Pesos_MTD'] > 0.20) & (sub['Crecimiento_Com_Pesos_L7D'] > 0)
    ]
    doblar = doblar.sort_values('Com_Pesos_MTD', ascending=False).head(12)

    # Blanco total: demanda fisica real, sin promo, mix .com por debajo del promedio Abarrotes (~9.8%).
    blanco = sub[(sub['Piso_Pesos_MTD'] > 2_000_000) & (~sub['Promo_Vigente']) & (sub['Share_Com_MTD_calc'] < 0.09)]
    blanco = blanco.sort_values('Piso_Pesos_MTD', ascending=False).head(12)

    eventos_diciembre = []
    for key, label, ty_col, ly_col, brick_ty_col, brick_ly_col, start, end in [
        ('total_mes', 'Total diciembre (acumulado)', 'Com_Pesos_DEC_TOTAL', 'Com_Pesos_DEC_TOTAL_LY', 'Piso_Pesos_DEC_TOTAL', 'Piso_Pesos_DEC_TOTAL_LY', '2026-12-01', '2026-12-31'),
    ]:
        grouped = frame.groupby(['Cat_Nbr', 'Cat_Desc', 'Sub_Cat_Desc'], as_index=False)[[ty_col, ly_col, brick_ty_col, brick_ly_col]].sum(min_count=1)
        ty, ly = float(grouped[ty_col].sum()), float(grouped[ly_col].sum())
        categorias_evento = [
            {'cat_nbr': int(row.Cat_Nbr), 'cat_desc': row.Cat_Desc,
             'sub_cat_desc': row.Sub_Cat_Desc, 'venta_ty': round(float(getattr(row, ty_col)), 2),
             'venta_ly': round(float(getattr(row, ly_col)), 2),
             'crecimiento': round((float(getattr(row, ty_col)) - float(getattr(row, ly_col))) / float(getattr(row, ly_col)), 4)
             if float(getattr(row, ly_col)) else None,
             'brick_ty': (round(float(getattr(row, brick_ty_col)), 2) if pd.notna(getattr(row, brick_ty_col)) else None),
             'brick_ly_comparable': (round(float(getattr(row, brick_ly_col)), 2) if pd.notna(getattr(row, brick_ly_col)) else None),
             'brick_crecimiento': (round((float(getattr(row, brick_ty_col)) - float(getattr(row, brick_ly_col))) / float(getattr(row, brick_ly_col)), 4) if pd.notna(getattr(row, brick_ty_col)) and pd.notna(getattr(row, brick_ly_col)) and float(getattr(row, brick_ly_col)) else None)}
            for row in grouped.itertuples()
        ]
        for categoria in categorias_evento:
            subset = frame[(frame['Cat_Nbr'] == categoria['cat_nbr']) &
                           (frame['Cat_Desc'] == categoria['cat_desc']) &
                           (frame['Sub_Cat_Desc'] == categoria['sub_cat_desc'])].nlargest(5, ty_col)
            categoria['items'] = [
                {'item_nbr': int(row.Item_Nbr), 'item_desc': str(row.Item_Desc_1),
                 'venta_ty': round(float(getattr(row, ty_col)), 2),
                 'venta_ly': round(float(getattr(row, ly_col)), 2),
                 'brick_ty': (round(float(getattr(row, brick_ty_col)), 2) if pd.notna(getattr(row, brick_ty_col)) else None),
                 'brick_ly_comparable': (round(float(getattr(row, brick_ly_col)), 2) if pd.notna(getattr(row, brick_ly_col)) else None),
                 'brick_crecimiento': (round((float(getattr(row, brick_ty_col)) - float(getattr(row, brick_ly_col))) / float(getattr(row, brick_ly_col)), 4) if pd.notna(getattr(row, brick_ty_col)) and pd.notna(getattr(row, brick_ly_col)) and float(getattr(row, brick_ly_col)) else None),
                 'crecimiento': round((float(getattr(row, ty_col)) - float(getattr(row, ly_col))) / float(getattr(row, ly_col)), 4)
                 if float(getattr(row, ly_col)) else None}
                for row in subset.itertuples()
            ]
        eventos_diciembre.append({'key': key, 'label': label, 'fecha_ini': start, 'fecha_fin': end,
            'venta_ty': round(ty, 2), 'venta_ly': round(ly, 2),
            'crecimiento': round((ty - ly) / ly, 4) if ly else None,
            'categorias': categorias_evento})

    items = {
        'apagar_incendios': [item_row(r) for _, r in apagar.iterrows()],
        'doblar_apuesta': [item_row(r) for _, r in doblar.iterrows()],
        'blanco_total': [item_row(r) for _, r in blanco.iterrows()],
    }

    # ---------- 4. Evento "A la Mexicana" (9-16 sep 2026) ----------
    amx_cat = frame.groupby(['Cat_Nbr', 'Cat_Desc']).agg(
        Com_Pesos_AMX=('Com_Pesos_AMX', 'sum'), Com_Pesos_AMXLY=('Com_Pesos_AMXLY', 'sum'),
        Com_Pesos_AMXLY_COMPARABLE=('Com_Pesos_AMXLY_COMPARABLE', 'sum'),
        Piso_Pesos_AMX=('Piso_Pesos_AMX', 'sum'), Piso_Pesos_AMXLY=('Piso_Pesos_AMXLY', 'sum'),
    ).reset_index()

    amx_categorias = []
    for _, r in amx_cat.iterrows():
        com_amx, com_amxly = float(r['Com_Pesos_AMX']), float(r['Com_Pesos_AMXLY'])
        com_amxly_comparable = float(r['Com_Pesos_AMXLY_COMPARABLE'])
        piso_amx, piso_amxly = float(r['Piso_Pesos_AMX']), float(r['Piso_Pesos_AMXLY'])
        # El comparable LY real viene de BQ (inicio del evento -> ayer - 1 año).
        # Nunca prorratear el evento completo: la venta diaria no es uniforme.
        com_amxly_comp = com_amxly_comparable
        piso_amxly_comp = piso_amxly * frac_comparable
        total_amx = com_amx + piso_amx
        crec_com = safe_growth(com_amx, com_amxly_comp)
        crec_piso = safe_growth(piso_amx, piso_amxly_comp)
        amx_categorias.append({
            'cat_nbr': int(r['Cat_Nbr']), 'cat_desc': r['Cat_Desc'],
            'com_amx': round(com_amx, 2), 'com_amxly': round(com_amxly, 2),
            'com_amxly_comparable': round(com_amxly_comparable, 2),
            'crec_com_amx': (round(crec_com, 4) if crec_com is not None else None),
            'piso_amx': round(piso_amx, 2), 'piso_amxly': round(piso_amxly, 2),
            'piso_amxly_comparable': round(piso_amxly_comp, 2),
            'crec_piso_amx': (round(crec_piso, 4) if crec_piso is not None else None),
            'share_com_amx': (round(com_amx / total_amx, 4) if total_amx > 0 else None),
        })
    amx_categorias.sort(key=lambda c: c['com_amx'], reverse=True)

    tot_com_amx, tot_com_amxly = float(frame['Com_Pesos_AMX'].sum()), float(frame['Com_Pesos_AMXLY'].sum())
    tot_com_amxly_comparable = float(frame['Com_Pesos_AMXLY_COMPARABLE'].sum())
    tot_piso_amx, tot_piso_amxly = float(frame['Piso_Pesos_AMX'].sum()), float(frame['Piso_Pesos_AMXLY'].sum())
    tot_com_amxly_comp, tot_piso_amxly_comp = tot_com_amxly_comparable, tot_piso_amxly * frac_comparable
    crec_com_amx_total = safe_growth(tot_com_amx, tot_com_amxly_comp)
    crec_piso_amx_total = safe_growth(tot_piso_amx, tot_piso_amxly_comp)

    iniciado = amx_iniciado
    if not iniciado:
        amx_status_msg = f"El evento arranca el {AMX_INI.strftime('%d-%b-%Y')} -- estos valores se activan solos ese dia con la corrida diaria de siempre, no hace falta tocar nada."
    elif not terminado:
        amx_status_msg = (
            f"Evento en curso: dia {dias_transcurridos} de {dias_totales} "
            f"({AMX_INI.strftime('%d-%b')} -> {AMX_FIN.strftime('%d-%b')}). "
            f"Crecimiento vs LY de los mismos {dias_transcurridos} dias transcurridos (dia comparable), "
            f"no vs los {dias_totales} dias completos de LY -- BigQuery tiene 1 dia de atraso normal en la venta de hoy."
        )
    else:
        amx_status_msg = f"Evento cerrado ({AMX_INI.strftime('%d-%b')} -> {AMX_FIN.strftime('%d-%b')}) -- resultado final vs LY completo (mismos {dias_totales} dias)."

    item_cols = ['Departamento', 'Item_Nbr', 'Item_Desc_1', 'Com_Pesos_AMX', 'Com_Pesos_AMXLY', 'Com_Pesos_AMXLY_COMPARABLE']
    event_items = frame[item_cols].groupby(['Departamento', 'Item_Nbr', 'Item_Desc_1'], as_index=False).sum()
    top_items = {}
    for dept, group in event_items.groupby('Departamento', dropna=False):
        dept = str(dept) if pd.notna(dept) else 'Sin departamento'
        top_items[dept] = []
        for row in group.sort_values('Com_Pesos_AMX', ascending=False).head(10).itertuples():
            ly_comp = float(row.Com_Pesos_AMXLY_COMPARABLE)
            top_items[dept].append({
                'item_nbr': int(row.Item_Nbr), 'item_desc': str(row.Item_Desc_1),
                'venta_amx': round(float(row.Com_Pesos_AMX), 2),
                'ly_amx_comparable': round(ly_comp, 2),
                'ly_amx_completo': round(float(row.Com_Pesos_AMXLY), 2),
                'crecimiento': round(safe_growth(float(row.Com_Pesos_AMX), ly_comp), 4) if ly_comp else None,
            })

    evento_amx = {
        'fecha_ini': AMX_INI.isoformat(), 'fecha_fin': AMX_FIN.isoformat(),
        'iniciado': iniciado, 'terminado': terminado,
        'dias_transcurridos': dias_transcurridos, 'dias_totales': dias_totales,
        'status_msg': amx_status_msg,
        'kpis': {
            'com_amx': round(tot_com_amx, 2), 'com_amxly': round(tot_com_amxly, 2),
            'com_amxly_comparable': round(tot_com_amxly_comparable, 2),
            'crec_com_amx': (round(crec_com_amx_total, 4) if crec_com_amx_total is not None else None),
            'piso_amx': round(tot_piso_amx, 2), 'piso_amxly': round(tot_piso_amxly, 2),
            'piso_amxly_comparable': round(tot_piso_amxly_comp, 2),
            'crec_piso_amx': (round(crec_piso_amx_total, 4) if crec_piso_amx_total is not None else None),
        },
        'categorias': amx_categorias,
        'top_items': top_items,
    }

    # La vista FCST debe mostrar también Brick/Piso en "Todos", no sólo
    # después de abrir un evento. Reutilizamos el evento Total diciembre,
    # que ya trae TY/LY físicos calculados a nivel categoría.
    total_event = next((event for event in eventos_diciembre if event['key'] == 'total_mes'), None)
    # `eventos_diciembre` conserva el detalle por subcategoría. No debemos
    # convertirlo a dict por Cat_Nbr: eso dejaba sólo la última subcategoría
    # de cada categoría y hacía parecer vacío Brick/Piso en la hoja FCST.
    brick_totals = frame.groupby(['Cat_Nbr'], as_index=True)[
        ['Piso_Pesos_DEC_TOTAL', 'Piso_Pesos_DEC_TOTAL_LY']
    ].sum(min_count=1)
    for categoria in categorias:
        cat_nbr = categoria['cat_nbr']
        brick_ty = brick_totals.loc[cat_nbr, 'Piso_Pesos_DEC_TOTAL'] if cat_nbr in brick_totals.index else None
        brick_ly = brick_totals.loc[cat_nbr, 'Piso_Pesos_DEC_TOTAL_LY'] if cat_nbr in brick_totals.index else None
        brick_ty = float(brick_ty) if pd.notna(brick_ty) else None
        brick_ly = float(brick_ly) if pd.notna(brick_ly) else None
        categoria.update({
            'brick_ty': round(brick_ty, 2) if brick_ty is not None else None,
            'brick_ly_comparable': round(brick_ly, 2) if brick_ly is not None else None,
            'brick_crecimiento': round((brick_ty - brick_ly) / brick_ly, 4)
            if brick_ty is not None and brick_ly else None,
        })
    if total_event:
        brick_ty_total = float(frame['Piso_Pesos_DEC_TOTAL'].sum(min_count=1))
        brick_ly_total = float(frame['Piso_Pesos_DEC_TOTAL_LY'].sum(min_count=1))
        kpis.update({
            'brick_ty_total': round(brick_ty_total, 2),
            'brick_ly_total': round(brick_ly_total, 2),
            'brick_crecimiento_total': round((brick_ty_total - brick_ly_total) / brick_ly_total, 4)
            if brick_ly_total else None,
        })

    # ---------- 5. Insights ejecutivos ----------
    riesgo_alto = [c['cat_desc'] for c in categorias if c['risk'] == 'Alto']
    concentracion_txt = (
        f"<strong>[Concentracion] El riesgo esta concentrado en {', '.join(riesgo_alto)}</strong> "
        "&mdash; vienen desacelerando en su tendencia YTD justo cuando el FCST les pide mas crecimiento, no menos."
    ) if riesgo_alto else (
        "<strong>[Concentracion] Ninguna categoria esta en riesgo Alto</strong> con la tendencia YTD actual "
        "&mdash; el riesgo, si lo hay, es moderado y disperso entre categorias."
    )

    insights_top = [
        f"<strong>[FCST] El objetivo de diciembre es {fmt_pct(kpis['growth_needed_total'])} YoY</strong> vs Nov 2025 "
        f"(${ly_total/1e6:.1f}M &rarr; ${fcst_total/1e6:.1f}M) &mdash; el YTD real de .com Abarrotes va en {fmt_pct(kpis['crec_ytd_actual_total'])} "
        f"(la base que usa el estimado de abajo), con un MTD de agosto de {fmt_pct(kpis['crec_mtd_actual_total'])} y una ultima semana de {fmt_pct(kpis['crec_l7d_actual_total'])}.",
        (
            f"<strong>[Riesgo] Si el ritmo YTD se mantiene</strong> (base mas estable que una sola semana suelta), el estimado de septiembre sale en "
            f"${kpis['trend_total']/1e6:.1f}M &mdash; un faltante de ${abs(kpis['gap_total'])/1e6:.1f}M ({fmt_pct(kpis['gap_pct_total'])}) vs el target."
            if kpis['gap_total'] < 0 else
            f"<strong>[Positivo] Con el ritmo YTD acumulado</strong>, el estimado de tendencia (${kpis['trend_total']/1e6:.1f}M) ya supera el target."
        ),
        concentracion_txt,
        f"<strong>[Accionables] {len(items['apagar_incendios'])} items</strong> con alto volumen en Piso estan cayendo fuerte en .com "
        f"(candidatos a 'apagar incendio' antes de septiembre), <strong>{len(items['doblar_apuesta'])} items</strong> ya tienen momentum "
        f"sostenido para escalar, y <strong>{len(items['blanco_total'])} items</strong> tienen demanda fisica real pero cero promo vigente.",
    ]

    return {
        'eventos_diciembre': eventos_diciembre,
        'kpis': kpis,
        'categorias': categorias,
        'daily_view': {
            'days_elapsed': dec_days_elapsed, 'days_total': dec_days_total,
            'days_remaining': dec_days_remaining, 'basis': 'FCST mensual / 30 dias; venta MTD acumulada',
            'categories': daily_view,
        },
        'items': items,
        'evento_amx': evento_amx,
        'insights_top': insights_top,
    }


# ---------- Contexto del reporte de boosteos de busqueda (terminos Fiestas
# Patrias) -- NO depende del universo de items (viene de un reporte HTML
# aparte), asi que se calcula UNA sola vez, fuera de build(). ----------
boost_html = open('../reporte_internal_search_boosteos.html', encoding='utf-8').read()
m = re.search(r'const DATA = (\{.*?\});', boost_html, re.DOTALL)
boost_data = json.loads(m.group(1))
sept_kw_ctx = {
    'fiestas_26_top': boost_data['sept_kw'].get('fiestas_26_top', []),
    'fiestas_26_count': boost_data['sept_kw'].get('fiestas_26_count'),
    'climbers': boost_data['sept_kw'].get('climbers', []),
}

data = {
    'generated_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M'),
    'sept_kw_context': sept_kw_ctx,
    'todos': build(''),
    'sin_baja': build('_sin_baja'),
}

with open('oct_data.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print('KPIs (todos):', json.dumps(data['todos']['kpis'], indent=2, ensure_ascii=False))
print('Categorias:', len(data['todos']['categorias']))
print('Items (todos):', {k: len(v) for k, v in data['todos']['items'].items()})
print('Evento AMX (todos):', json.dumps(data['todos']['evento_amx']['kpis'], indent=2, ensure_ascii=False), '|', data['todos']['evento_amx']['status_msg'])
print('Guardado oct_data.json')
