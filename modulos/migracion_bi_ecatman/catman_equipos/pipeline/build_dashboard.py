# -*- coding: utf-8 -*-
"""build_dashboard.py generico -- ensambla el HTML final para cualquier
equipo a partir de las plantillas compartidas en templates/.
Uso: python build_dashboard.py <team_key>
"""
import sys
import json

from _common import team_dir, get_team_cfg, PIPELINE_DIR

team_key = sys.argv[1]
cfg = get_team_cfg(team_key)
out_dir = team_dir(team_key)
tpl_dir = PIPELINE_DIR / 'templates'


def read(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


shell = read(tpl_dir / 'tpl_shell.html')
tab1_html = read(tpl_dir / 'tpl_tab1.html')
tab2_html = read(tpl_dir / 'tpl_tab2.html')
tab3_html = read(tpl_dir / 'tpl_tab3.html')
tab4_html = read(tpl_dir / 'tpl_tab4.html')
tab1_js = read(tpl_dir / 'tpl_tab1.js')
tab2_js = read(tpl_dir / 'tpl_tab2.js')
tab3_js = read(tpl_dir / 'tpl_tab3.js')
tab4_js = read(tpl_dir / 'tpl_tab4.js')
tab7_html = read(tpl_dir / 'tpl_tab7.html')
tab7_js = read(tpl_dir / 'tpl_tab7.js')

with open(out_dir / 'dashboard_data.json', 'r', encoding='utf-8') as f:
    data1 = json.load(f)
with open(out_dir / 'explorer_data.json', 'r', encoding='utf-8') as f:
    data2 = json.load(f)
# Octubre tiene un payload dedicado. `sept_data.json` queda únicamente como
# fallback para dashboards históricos; no debe ganar por accidente si está
# stale (ese era el bug que dejaba la pestaña vacía).
period_data_path = out_dir / 'oct_data.json'
if not period_data_path.exists():
    period_data_path = out_dir / 'sept_data.json'
with open(period_data_path, 'r', encoding='utf-8') as f:
    data3 = json.load(f)
journey_path = out_dir / 'journey_digital.html'
if not journey_path.exists():
    raise FileNotFoundError(f'No se encontró {journey_path}. Corre build_journey.py antes del dashboard.')
journey_src = journey_path.read_text(encoding='utf-8')

def compact_total_explorer(payload):
    """Keep Total Departamentos under Puppy Pages' 50 MB limit.

    The consolidated view keeps the operational item metrics and LY columns
    needed for exact totals, but drops margin/2YS fields that are not used by
    its UI. Individual team explorers remain unchanged.
    """
    removable = {
        'Costo_Unit', 'Impresiones_Adobe', 'Diferenciador_Venta_MTD',
        'Diferenciador_Venta_L7D', 'Piezas_Orden_Com_MTD', 'Tipo_Socio_Estimado',
    }
    keep_idx = [i for i, c in enumerate(payload['columns']) if c not in removable]
    columns = [payload['columns'][i] for i in keep_idx]
    return {
        **payload,
        'columns': columns,
        'rows': [[row[i] for i in keep_idx] for row in payload['rows']],
        'numeric_fields': [c for c in payload['numeric_fields'] if c in columns],
        'hidden_fields': [c for c in payload.get('hidden_fields', []) if c in columns],
    }


if team_key == 'total_departamentos':
    data2 = compact_total_explorer(data2)

n_cats = len(data1['todos']['categorias'])

html = (
    shell
    .replace('__TAB1__', tab1_html)
    .replace('__TAB2__', tab2_html)
    .replace('__TAB3__', tab3_html)
    .replace('__TAB4__', tab4_html)
    .replace('__TAB7__', tab7_html)
    .replace('__SCRIPT1__', tab1_js)
    .replace('__SCRIPT2__', tab2_js)
    .replace('__SCRIPT3__', tab3_js)
    .replace('__SCRIPT4__', tab4_js)
    .replace('__SCRIPT7__', tab7_js.replace('__JOURNEY_SRC__', json.dumps(journey_src, ensure_ascii=False).replace('</', '<\\/')))
    .replace('__DATA1__', json.dumps(data1, ensure_ascii=False, separators=(',', ':')))
    .replace('__DATA2__', json.dumps(data2, ensure_ascii=False, separators=(',', ':')))
    .replace('__DATA3__', json.dumps(data3, ensure_ascii=False, separators=(',', ':')))
    .replace('__GENERATED_AT__', data1['generated_at'])
    .replace('__AREA__', cfg['area'])
    .replace('__OWNER__', cfg['owner'])
    .replace('__N_CATS__', str(n_cats))
)

# tab1_html/tab2_html tambien traen __AREA__/__OWNER__ -- ya se sustituyeron
# arriba porque se insertaron ANTES del segundo bloque de .replace().

out_path = out_dir / f'tablero_insights_com_{team_key}.html'
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"[{team_key}] Guardado {out_path}")
print(f"[{team_key}] Tamano: {round(len(html) / 1024, 1)} KB")
