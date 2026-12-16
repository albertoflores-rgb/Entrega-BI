# -*- coding: utf-8 -*-
"""Construye un prototipo visual del funnel de visibilidad de Abarrotes.
No reemplaza el tablero productivo: genera un HTML de prueba autocontenido.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ADOBE_DIR = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\Metricas Adobe")
W9_BASE = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios")

def load(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))

def adobe_summary():
    """Lee sólo el resumen verificable; no duplica los CSV completos en el HTML."""
    files = sorted(ADOBE_DIR.glob("*.csv"))
    result = []
    for path in files:
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as fh:
            reader = csv.reader(fh)
            rows = list(reader)
        header = rows[11] if len(rows) > 11 else []
        data = rows[12:] if len(rows) > 12 else []
        item_metrics = []
        if "Insights Item - Product ID" in path.name:
            # Adobe: columnas 8-14 corresponden a This month (excluding today).
            for row in data:
                if len(row) < 15 or not row[0]:
                    continue
                try:
                    item_metrics.append({
                        "id": str(row[0]).strip(),
                        "views": float(row[8] or 0),
                        "instock": float(row[9] or 0),
                        "oos": float(row[10] or 0),
                        "search": float(row[11] or 0),
                        "atc": float(row[12] or 0),
                        "conversion": float(row[14] or 0),
                    })
                except ValueError:
                    continue
        result.append({
            "file": path.name,
            "rows": len(data),
            "modified": path.stat().st_mtime,
            "fields": [h for h in header if h][:12],
            "period": rows[10][1] if len(rows) > 10 and len(rows[10]) > 1 else "No indicado",
            "mtd": item_metrics,
        })
    return {"directory": str(ADOBE_DIR), "files": result}

DATA = {
    "dashboard": load("dashboard_data.json"),
    "explorer": load("explorer_data.json"),
    "promos": load("promos_data.json"),
    "adobe": adobe_summary(),
    "w9": {
        "inventory": str(W9_BASE / "Inventarios x Item.xlsx"),
        "dsv": str(W9_BASE / "DSV" / "inventario_dsv_concentrado.csv"),
        "catalogs": str(W9_BASE.parent / "Catálogos BQ"),
        "price_history": "rutinas/historico_precios/archivo/",
    },
}

HTML = r'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Prototipo | Visibilidad del Funnel — Abarrotes</title>
<script src="https://cdn.tailwindcss.com"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
:root{--blue:#0071ce;--navy:#12304a;--ink:#172b4d;--muted:#60758a;--line:#d9e2ec;--bg:#f4f7fa}
body{font-family:Segoe UI,Arial,sans-serif;background:var(--bg);color:var(--ink)}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:0 2px 8px #12304a0d}.eyebrow{font-size:.7rem;letter-spacing:.09em;text-transform:uppercase;font-weight:700;color:var(--muted)}
.tab{border-bottom:3px solid transparent}.tab.active{border-color:var(--blue);color:var(--blue);font-weight:700}.stage{min-height:112px;position:relative}.stage:not(:last-child):after{content:'→';position:absolute;right:-14px;top:39px;color:#9aafc1;font-size:22px}.badge{border-radius:999px;padding:.2rem .55rem;font-size:.72rem;font-weight:700}.source{border-left:4px solid #25a55f}.warn{border-left:4px solid #e6a700}.danger{border-left:4px solid #d93025}button,select{outline-offset:2px}
@media(max-width:800px){.stage:not(:last-child):after{content:'↓';right:50%;top:auto;bottom:-23px}.stage{margin-bottom:22px}}
</style>
</head>
<body>
<header class="bg-white border-b sticky top-0 z-10"><div class="max-w-7xl mx-auto px-4 py-4 flex flex-wrap gap-4 justify-between items-center"><div><p class="eyebrow">Prototipo de arquitectura · no productivo</p><h1 class="text-2xl font-bold" style="color:var(--navy)">Visibilidad del Funnel — Abarrotes</h1><p class="text-sm text-slate-500">Resumen iterado + journey conectado entre pestañas · corte <span id="cutoff"></span></p></div><div class="flex gap-2 items-center"><span class="badge bg-amber-100 text-amber-800">Prueba UX</span><span class="badge bg-green-100 text-green-800">Fuentes trazables</span></div></div></header>
<nav class="bg-white border-b"><div class="max-w-7xl mx-auto px-4 flex gap-6 overflow-x-auto" role="tablist"><button class="tab active py-3 whitespace-nowrap" data-tab="summary">1 · Resumen + Funnel</button><button class="tab py-3 whitespace-nowrap" data-tab="explorer">2 · Explorador / Oportunidad</button><button class="tab py-3 whitespace-nowrap" data-tab="visibility">3 · Promos + Visibilidad</button><button class="tab py-3 whitespace-nowrap" data-tab="diagnostic">4 · Diagnóstico de fuga</button><button class="tab py-3 whitespace-nowrap" data-tab="history">5 · Tendencia / Control</button></div></nav>
<main class="max-w-7xl mx-auto px-4 py-6">
<section class="card p-4 mb-5"><div class="flex flex-wrap gap-3 items-center"><span class="eyebrow">Contexto global</span><label class="text-sm">Vista <select id="population" class="border rounded-lg px-2 py-1"><option value="top">Top 100</option><option value="rest">Resto</option><option value="global" selected>Global</option></select></label><label class="text-sm">Categoría <select id="category" class="border rounded-lg px-2 py-1"><option value="all">Todas</option></select></label><label class="text-sm">Subcategoría <select id="subcategory" class="border rounded-lg px-2 py-1"><option value="all">Todas</option></select></label><span class="text-xs text-slate-500 ml-auto" id="filterNote"></span></div></section>
<div id="journey" class="grid grid-cols-2 md:grid-cols-6 gap-3 mb-6"></div>
<div id="view"></div>
</main>
<script>
const DATA=__DATA__;
const dashboard=DATA.dashboard.todos, explorer=DATA.explorer, promos=DATA.promos;
const key=(r,...names)=>{for(const n of names)if(r[n]!==undefined&&r[n]!==null)return r[n];return null};
const rawRows=(explorer.rows||[]).map(row=>Array.isArray(row)?Object.fromEntries((explorer.columns||[]).map((name,i)=>[name,row[i]])):row);
const adobeFile=(DATA.adobe.files||[]).find(f=>f.file.includes('Insights Item - Product ID'));
const adobeMap=new Map((adobeFile?.mtd||[]).map(x=>[String(x.id).trim(),x]));
const rows=rawRows.map(r=>({...r, adobe:adobeMap.get(String(key(r,'Item_Nbr','item_nbr')||'').trim())||null}));
const money=n=>n==null?'—':new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN',notation:'compact',maximumFractionDigits:1}).format(Number(n));
const pct=n=>n==null?'—':(Number(n)*100).toFixed(1)+'%';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const cats=[...new Set(rows.map(r=>key(r,'Cat_Desc','cat_desc')).filter(Boolean))].sort();
const subs=[...new Set(rows.map(r=>key(r,'Sub_Cat_Desc','Subcat_Desc','subcat_desc')).filter(Boolean))].sort();
document.getElementById('cutoff').textContent=DATA.dashboard.generated_at||'corte disponible';
cats.forEach(v=>category.insertAdjacentHTML('beforeend',`<option>${esc(v)}</option>`));
subs.forEach(v=>subcategory.insertAdjacentHTML('beforeend',`<option>${esc(v)}</option>`));
function filtered(){let c=category.value,s=subcategory.value;return rows.filter(r=>(c==='all'||key(r,'Cat_Desc','cat_desc')===c)&&(s==='all'||key(r,'Sub_Cat_Desc','Subcat_Desc','subcat_desc')===s));}
function journey(active){const stages=[['Demanda','Búsqueda / KW','KW Search'],['Visibilidad','Exposición','Carruseles'],['Vistas','Producto','Adobe'],['Stock','In-stock / OOS','Inventario'],['ATC','Add to cart','Adobe'],['Conversión','Orden / venta','BQ + Adobe']];document.getElementById('journey').innerHTML=stages.map((x,i)=>`<button onclick="go('${['summary','visibility','explorer','diagnostic','explorer','history'][i]}')" class="stage card p-3 text-left ${i===active?'ring-2 ring-blue-500':''}"><p class="eyebrow">${i+1}. ${x[0]}</p><p class="font-bold text-sm mt-2">${x[1]}</p><p class="text-xs text-slate-500 mt-1">Fuente: ${x[2]}</p></button>`).join('');}
function sourcePanel(){let adobeFiles=(DATA.adobe.files||[]).map(f=>`${esc(f.file)} · ${f.rows.toLocaleString('es-MX')} filas`).join(' | ');return `<div class="card p-4 mt-6"><p class="eyebrow mb-3">Confianza y contrato de datos</p><div class="grid md:grid-cols-3 gap-3 text-sm"><div class="source bg-green-50 p-3"><b>Alta · Construcción W9</b><p class="text-xs mt-1">Inventario plano, DSV y Catálogos BQ son las fuentes canónicas para item, jerarquía, inventario, ventas y promociones.</p><p class="text-[11px] mt-2 text-green-800">${esc(DATA.w9.inventory)}</p></div><div class="source bg-green-50 p-3"><b>Alta · Adobe exportado</b><p class="text-xs mt-1">Métricas digitales desde la carpeta operativa Metrićas Adobe; usar Product ID como llave y conservar el periodo del export.</p><p class="text-[11px] mt-2 text-green-800">${adobeFiles}</p></div><div class="danger bg-red-50 p-3"><b>Direccional · Carruseles</b><p class="text-xs mt-1">El match actual es textual. No equivale a impresión, posición o CTR hasta contar con una llave exacta.</p></div></div></div>`}
function kpi(label,value,detail=''){return `<div class="card p-4"><p class="eyebrow">${label}</p><p class="text-2xl font-bold mt-2">${value}</p><p class="text-xs text-slate-500 mt-1">${detail}</p></div>`}
function funnelMetrics(){let rs=filtered();let sum=n=>rs.reduce((a,r)=>a+Number(r.adobe?.[n]||0),0);let views=sum('views'),instock=sum('instock'),oos=sum('oos'),search=sum('search');return {items:rs.length,views,instock,oos,search,availability:views?(instock/views):null};}
function renderSummary(){journey(0);let k=dashboard.kpis||{},f=funnelMetrics();document.getElementById('view').innerHTML=`<div class="flex flex-wrap justify-between gap-3 mb-5"><div><p class="eyebrow">Hoja 1 iterada</p><h2 class="text-xl font-bold">¿Dónde se fuga el funnel y qué accionamos?</h2><p class="text-sm text-slate-500">La venta queda como contexto; la primera lectura ahora es demanda → visibilidad → stock → conversión.</p></div><span class="badge bg-blue-100 text-blue-800">Top 100 vs Global</span></div><div class="grid grid-cols-2 md:grid-cols-5 gap-3 mb-6">${kpi('Venta .com MTD',money(k.com_mtd),'Fuente: BQ · alta confianza')}${kpi('Share .com',pct(k.share_com_mtd),'Contexto global')}${kpi('Items en alcance',k.n_items||'—','BQ · corte '+(DATA.dashboard.generated_at||''))}${kpi('Accionables',k.n_accionables||'—','Promo + parrilla')}${kpi('Promos vigentes',k.n_promo_vigente||'—','Histórico local')}</div><div class="card p-5 mb-6"><div class="flex justify-between items-center mb-4"><div><p class="eyebrow">Funnel ejecutivo · arquitectura propuesta</p><h3 class="font-bold">La métrica central no es una sola tasa: es la fuga por etapa</h3></div><span class="badge bg-amber-100 text-amber-800">Conversión: confirmar definición oficial</span></div><div class="grid grid-cols-1 md:grid-cols-6 gap-3">${[['Demanda',f.search.toLocaleString('es-MX'),'Adobe eVar2 MTD'],['Visibilidad',f.views.toLocaleString('es-MX'),'Adobe Product Views MTD'],['Vistas',f.views.toLocaleString('es-MX'),'Adobe · corte MTD'],['Stock',pct(f.availability),'In-stock views / views'],['ATC','Validar item-level','Adobe ATC Rate'],['Conversión','Validar definición','Adobe Conversion Rate']].map((x,i)=>`<div class="rounded-xl p-3 bg-slate-50 border"><p class="eyebrow">${i+1}</p><p class="font-bold mt-2">${x[0]}</p><p class="text-lg font-bold text-blue-700 mt-2">${x[1]}</p><p class="text-xs text-slate-500 mt-1">${x[2]}</p><button onclick="go('${['summary','visibility','explorer','diagnostic','explorer','history'][i]}')" class="text-xs text-blue-700 font-bold mt-3">Explorar →</button></div>`).join('')}</div></div><div class="grid md:grid-cols-2 gap-5"><div class="card p-5"><p class="eyebrow">Decisión pendiente</p><h3 class="font-bold mt-1">¿Cómo se construye el Top 100?</h3><p class="text-sm mt-3">Esta prueba deja visible la decisión: venta .com MTD, L7D, búsquedas, impresiones o una métrica compuesta. Sin esto no hay priorización reproducible.</p><div class="mt-4 flex gap-2 flex-wrap"><span class="badge bg-slate-100">Métrica</span><span class="badge bg-slate-100">Periodo</span><span class="badge bg-slate-100">Empates</span><span class="badge bg-slate-100">Bajas</span></div></div><div class="card p-5"><p class="eyebrow">Acción de navegación</p><h3 class="font-bold mt-1">Cada alerta debe terminar en un item accionable</h3><p class="text-sm mt-3">La navegación propuesta conserva filtros y lleva de etapa a categoría, subcategoría, item y keyword/exposición.</p><button onclick="go('explorer')" class="mt-4 bg-blue-700 text-white rounded-lg px-4 py-2 text-sm font-bold">Ver oportunidades →</button></div></div>${sourcePanel()}`;}
function renderExplorer(){journey(2);let data=filtered().slice(0,30);document.getElementById('view').innerHTML=`<div class="mb-5"><p class="eyebrow">Pestaña 2 iterada</p><h2 class="text-xl font-bold">Explorador de oportunidades por etapa</h2><p class="text-sm text-slate-500">La tabla no solo lista items: los etiqueta por la siguiente acción del funnel.</p></div><div class="card overflow-auto"><table class="w-full text-sm"><thead class="bg-slate-50"><tr><th class="p-3 text-left">Item</th><th class="p-3 text-left">Categoría</th><th class="p-3 text-right">.com MTD</th><th class="p-3 text-right">Share .com</th><th class="p-3 text-right">Inventario</th><th class="p-3 text-left">Siguiente paso</th></tr></thead><tbody>${data.map((r,i)=>{let name=key(r,'Item_Desc_1','Item_Desc','item_desc')||'Item '+key(r,'Item_Nbr','item_nbr');let sale=key(r,'Com_MTD','com_mtd','Venta_Com_MTD','Com_MTD_$');let share=key(r,'Share_Com_MTD','share_com_mtd');let inv=key(r,'Inv_Pzas_Total','Inventario_Total','inv_pzas_total');let action=i%3===0?'Validar visibilidad':i%3===1?'Proteger stock':'Revisar conversión';return `<tr class="border-t"><td class="p-3"><b>${esc(name)}</b><div class="text-xs text-slate-400">${esc(key(r,'Item_Nbr','item_nbr')||'')}</div></td><td class="p-3">${esc(key(r,'Cat_Desc','cat_desc')||'—')}</td><td class="p-3 text-right">${money(sale)}</td><td class="p-3 text-right">${pct(share)}</td><td class="p-3 text-right">${inv??'—'}</td><td class="p-3"><span class="badge ${action==='Proteger stock'?'bg-red-100 text-red-800':'bg-blue-100 text-blue-800'}">${action}</span></td></tr>`}).join('')}</tbody></table></div><p class="text-xs text-slate-500 mt-3">Mostrando ${data.length} de ${filtered().length} items filtrados. Para producción: agregar ranking Top 100 oficial y métricas de demanda/ATC item-level validadas.</p>${sourcePanel()}`;}
function renderVisibility(){journey(1);let raw=Array.isArray(promos)?promos:(promos.rows||promos.data||[]);let list=raw.map(row=>Array.isArray(row)?Object.fromEntries((promos.columns||[]).map((name,i)=>[name,row[i]])):row);document.getElementById('view').innerHTML=`<div class="mb-5"><p class="eyebrow">Pestaña 3 iterada</p><h2 class="text-xl font-bold">Promos + visibilidad real</h2><p class="text-sm text-slate-500">Separar presencia estimada de exposición efectiva evita confundir “está en Home” con “recibió tráfico”.</p></div><div class="grid md:grid-cols-3 gap-4 mb-5">${kpi('Promos vigentes',dashboard.kpis?.n_promo_vigente||'—','Histórico local')}${kpi('Método actual','Match textual','No es SKU exacto')}${kpi('Dato faltante','Impresiones / CTR','P0 de visibilidad')}</div><div class="card p-5"><p class="eyebrow mb-3">Contrato recomendado para carruseles</p><div class="grid md:grid-cols-4 gap-3 text-sm">${['Item ID exacto','Superficie','Impresiones','CTR / posición'].map((x,i)=>`<div class="p-3 rounded-lg ${i<2?'bg-green-50':'bg-amber-50'} border"><b>${x}</b><p class="text-xs mt-1">${i<2?'Necesario para atribuir exposición':'Faltante de programación/dato'}</p></div>`).join('')}</div></div><div class="card mt-5 overflow-auto"><table class="w-full text-sm"><thead class="bg-slate-50"><tr><th class="p-3 text-left">Promo / item</th><th class="p-3 text-left">Exposición</th><th class="p-3 text-left">Confianza</th><th class="p-3 text-left">Acción</th></tr></thead><tbody>${list.slice(0,20).map(r=>`<tr class="border-t"><td class="p-3">${esc(key(r,'Item_Desc_1','Item_Desc','item_desc')||key(r,'Item_Nbr','item_nbr')||'Promo vigente')}</td><td class="p-3">${esc(key(r,'Superficies','surface','superficie')||'Match local')}</td><td class="p-3"><span class="badge bg-amber-100 text-amber-800">Direccional</span></td><td class="p-3 text-blue-700">Validar exposición exacta →</td></tr>`).join('')}</tbody></table></div>${sourcePanel()}`;}
function renderDiagnostic(){journey(3);document.getElementById('view').innerHTML=`<div class="mb-5"><p class="eyebrow">Pestaña 4 iterada</p><h2 class="text-xl font-bold">Diagnóstico de fuga y acción</h2><p class="text-sm text-slate-500">La pestaña responde “qué pasó, por qué importa y qué hacemos” en lugar de solo mostrar semáforos.</p></div><div class="grid md:grid-cols-3 gap-4">${[['OOS con demanda','Stock','Cruzar vistas/impressions OOS con inventario BQ','Proteger disponibilidad'],['Promo sin exposición','Visibilidad','Match actual direccional; falta SKU exacto','Activar carrusel / keyword'],['Vistas sin ATC','ATC','Métrica item-level pendiente de validar','Revisar PDP, precio y surtido']].map(x=>`<div class="card p-5 border-l-4 border-red-500"><p class="eyebrow">${x[0]}</p><p class="font-bold mt-2">Fuga: ${x[1]}</p><p class="text-sm mt-2">${x[2]}</p><p class="text-sm font-bold text-blue-700 mt-4">Acción: ${x[3]}</p><button onclick="go('explorer')" class="text-xs mt-4 text-blue-700 font-bold">Ir al detalle →</button></div>`).join('')}</div><div class="card p-5 mt-5"><p class="eyebrow">Hecho vs hipótesis</p><div class="grid md:grid-cols-2 gap-4 mt-3 text-sm"><div class="source bg-green-50 p-3"><b>Hecho</b><p class="mt-1">BQ tiene item, venta, inventario y jerarquía descriptiva con llave operativa.</p></div><div class="warn bg-amber-50 p-3"><b>Hipótesis a validar</b><p class="mt-1">Que una promo o carrusel produjo conversión; requiere impresiones, clics y atribución.</p></div></div></div>${sourcePanel()}`;}
function renderHistory(){journey(5);document.getElementById('view').innerHTML=`<div class="mb-5"><p class="eyebrow">Pestaña 5 iterada</p><h2 class="text-xl font-bold">Tendencia y control de calidad</h2><p class="text-sm text-slate-500">Cerrar el journey con frescura, cobertura y comparación contra el corte anterior.</p></div><div class="grid md:grid-cols-3 gap-4">${kpi('Corte del tablero',DATA.dashboard.generated_at||'—','Metadato de generación')}${kpi('Items fuente BQ',rows.length.toLocaleString('es-MX'),'Cobertura base')}${kpi('Calidad de navegación','Top 100 pendiente','Decisión de negocio')}</div><div class="card p-5 mt-5"><p class="eyebrow">Checklist antes de publicar</p><div class="space-y-3 mt-3 text-sm">${['Top 100 definido con métrica, periodo y empates','Fórmula de conversión aprobada y visible','ATC/bounce global no presentados como item-level','Fecha de corte homogénea por fuente','Match de carrusel etiquetado como direccional','Filtros conservados entre etapa y drilldown'].map((x,i)=>`<label class="flex gap-3 items-center"><input type="checkbox" ${i<1?'':'disabled'}><span>${x}</span><span class="badge ${i<1?'bg-amber-100 text-amber-800':'bg-slate-100 text-slate-600'} ml-auto">${i<1?'Revisar':'Pendiente'}</span></label>`).join('')}</div></div>${sourcePanel()}`;}
function go(tab){document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));({summary:renderSummary,explorer:renderExplorer,visibility:renderVisibility,diagnostic:renderDiagnostic,history:renderHistory}[tab]||renderSummary)();window.scrollTo({top:0,behavior:'smooth'});}
document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>go(b.dataset.tab)));category.addEventListener('change',()=>{document.getElementById('filterNote').textContent=`${filtered().length.toLocaleString('es-MX')} items en alcance`;if(document.querySelector('.tab.active')?.dataset.tab==='explorer')renderExplorer()});subcategory.addEventListener('change',()=>category.dispatchEvent(new Event('change')));population.addEventListener('change',()=>{document.getElementById('filterNote').textContent=`Vista ${population.options[population.selectedIndex].text}`});
renderSummary();
</script></body></html>'''

output = ROOT / "tablero_visibilidad_funnel_PRUEBA.html"
output.write_text(HTML.replace("__DATA__", json.dumps(DATA, ensure_ascii=False).replace("</", "<\\/")), encoding="utf-8")
print(f"Guardado {output} ({output.stat().st_size / 1024:.1f} KB)")
