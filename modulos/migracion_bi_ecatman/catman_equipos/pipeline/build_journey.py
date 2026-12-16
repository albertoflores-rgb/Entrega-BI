"""Build a local VP-ready digital metrics draft from Adobe CSV + promo exposure."""
from __future__ import annotations

import csv
import html
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\Metricas Adobe\Insights Item - Product ID (evar168).csv")
RIVERSAND_PATH = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Riversand Boosteos\Riversand.csv")
KW_SEARCH_PATH = Path(r"C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\Metricas Adobe\KW Search - Internal Search Terms (eVar2).csv")
INVENTORY_PATH = ROOT / "tablero_insights_com_{team_key}" / "merged_full.csv"
PROMOS_PATH = ROOT / "tablero_insights_com_{team_key}" / "promos_data.json"
OUTPUT = ROOT / "tablero_insights_com_{team_key}" / "journey_digital.html"

METRICS = [
    "views", "in_stock_views", "oos_views", "searches", "atc_rate", "engagement", "conversion"
]
GROUPS = {"ty": 1, "tm": 8, "tw": 15}
HEADER_NAMES = [
    "Product Views", "In Stock Product Views (ev63)", "OOS Product Views (ev62)",
    "Internal Search Terms (eVar2) Instances", "ATC Rate [Official]",
    "Bounces - Engagement (Official)", "Conversion Rate",
]

DESCRIPTION_STOPWORDS = {
    # Conectores, artículos y palabras estructurales.
    "para", "con", "sin", "del", "las", "los", "una", "uno", "por", "que", "sus",
    "son", "más", "mas", "como", "entre", "sobre", "desde", "hasta", "este", "esta",
    "estos", "estas", "cada", "todo", "toda", "todos", "todas", "cualquier", "cuales",
    "donde", "cuando", "quien", "cual", "al", "de", "la", "el", "y", "en", "a", "o", "e",
    # Unidades y palabras de empaque demasiado genéricas.
    "tipo", "pza", "pzas", "pieza", "piezas", "envase", "envases", "presentación", "presentacion",
    "contenido", "cantidad", "paquete", "paquetes", "pack", "unidad", "unidades", "gramos",
    "gramo", "kilogramos", "kilogramo", "litros", "litro", "mililitros", "mililitro", "cm",
    "sam's", "sams", "club", "mx", "x",
    # Verbos narrativos y lenguaje editorial/promocional que no describe el artículo.
    "disfruta", "disfrutar", "disfrute", "prepara", "preparar", "preparación", "preparacion",
    "elabora", "elaborar", "sirve", "servir", "agrega", "agregar", "consigue", "consigue",
    "lleva", "llevar", "ideal", "perfecto", "perfecta", "perfectos", "perfectas", "mejor",
    "mejores", "nuevo", "nueva", "nuevos", "nuevas", "gran", "grandes", "buen", "buena",
    "buenos", "buenas", "cualquier", "temporada", "año", "ano", "años", "fin", "semana",
    "ocasión", "ocasion", "familia", "familias", "favorito", "favorita", "favoritos", "favoritas",
    "encanta", "encantar", "delicioso", "deliciosa", "deliciosos", "deliciosas", "rico", "rica",
    "ricos", "ricas", "fácil", "facil", "fáciles", "faciles", "disfrutar", "cocinar", "cocina",
    "cocinado", "cocinada", "puedes", "puede", "guisar", "guisarlo", "acompaña", "acompañar",
    "acompañamiento", "acompanamiento", "receta", "recetas", "comida", "formas", "diversas",
    "diversos", "japonesa", "japonesas", "mexicana", "mexicanas", "italiana", "italianas",
    # Ruido de HTML frecuente en descripciones comerciales.
    "nbsp", "amp", "quot", "br", "strong", "b", "i",
}


def number(value: str) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def normalize_keyword(value: str) -> str:
    """Use one stable key for Adobe, Riversand and browser-side matching."""
    text = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip().casefold()


def normalize_item(value: str) -> str:
    value = str(value or "").strip()
    return value.lstrip("0") or "0"


def read_promos() -> dict[str, dict]:
    if not PROMOS_PATH.exists():
        return {}
    data = json.loads(PROMOS_PATH.read_text(encoding="utf-8"))
    return {normalize_item(item.get("item_nbr")): item for item in data.get("items", [])}


def read_inventory() -> dict[str, dict[str, str]]:
    """Canonical item attributes come from the inventory/operational extract."""
    with INVENTORY_PATH.open(encoding="utf-8-sig", newline="") as source:
        result = {}
        for row in csv.DictReader(source):
            item = normalize_item(row.get("Item_Nbr", ""))
            if item and item != "0":
                result[item] = {
                    "item_description": row.get("Item_Desc_1", "") or row.get("Item_Desc_2", ""),
                    "category": row.get("Cat_Desc", "") or "Sin categoría",
                    "subcategory": row.get("Sub_Cat_Desc", "") or "Sin subcategoría",
                }
    return result


def split_keywords(value: str) -> list[str]:
    """Splits Riversand KW values using quoted phrases as the source contract."""
    quoted = [item.strip() for item in re.findall(r'"([^"]+)"', value or "") if item.strip()]
    if quoted:
        return list(dict.fromkeys(quoted))
    return [item.strip() for item in re.split(r"[,;|\\n]+", value or "") if item.strip()]


def short_description(value: str) -> str:
    """Create a compact, readable description from Riversand commercial copy."""
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(value or "")))
    text = re.sub(r"\s+", " ", text).strip()
    first_sentence = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]
    return first_sentence[:180].rstrip() or text[:180].rstrip()


def description_keywords(description: str) -> list[str]:
    """Extract useful searchable terms from an item description.

    The displayed term keeps accents/casing-friendly text, while matching in the
    dashboard remains case-insensitive. Generic catalog glue words and units are
    omitted so coverage reflects shopper intent rather than noise.
    """
    text = unicodedata.normalize("NFC", str(description or "")).lower()
    text = re.sub(r"<[^>]+>|&[a-záéíóúüñ]+;", " ", text)
    tokens = re.findall(r"[a-záéíóúüñ]{3,}", text)
    result = []
    for token in tokens:
        if token not in DESCRIPTION_STOPWORDS and token not in result:
            result.append(token)
    return result


def read_keywords(item_ids: set[str]) -> dict[str, dict[str, list[str] | str]]:
    """Reads Riversand assignments and short product descriptions for matching items."""
    if not RIVERSAND_PATH.is_file():
        raise FileNotFoundError(f"No se encontró Riversand: {RIVERSAND_PATH}")
    with RIVERSAND_PATH.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fallback_description_field = next(
            (field for field in reader.fieldnames or []
             if "comercial" in field.lower() and "web" in field.lower()),
            "",
        )
        result = {}
        for row in reader:
            item = normalize_item(row.get("Número de Artículo", ""))
            if item in item_ids and item not in result:
                result[item] = {
                    "keywords": split_keywords(row.get("Keywords") or ""),
                    "description": (
                        row.get(fallback_description_field)
                        or ""
                    ).strip(),
                }
    return result


def read_search_keywords() -> dict[str, dict[str, float]]:
    """Reads TM/TW keyword demand directly from Adobe's search export."""
    with KW_SEARCH_PATH.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.reader(source))
    result = {}
    for values in rows[12:]:
        if len(values) < 11 or not values[0].strip() or values[0] == "(Low Traffic)":
            continue
        result[normalize_keyword(values[0])] = {
            "term": values[0].strip(),
            "tm_searches": number(values[1]), "tm_atc": number(values[2]),
            "tm_impressions": number(values[3]), "tm_instances": number(values[4]),
            "tm_null": number(values[5]), "tw_searches": number(values[6]),
            "tw_atc": number(values[7]), "tw_impressions": number(values[8]),
            "tw_instances": number(values[9]), "tw_null": number(values[10]),
        }
    return result


def read_rows() -> list[dict]:
    promos = read_promos()
    inventory = read_inventory()
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.reader(source))
    if len(rows) < 13:
        raise ValueError("El CSV de Adobe no contiene las filas de encabezado esperadas")
    abarrotes_items = set(inventory)
    item_ids = {
        normalize_item(values[0])
        for values in rows[12:]
        if values and values[0].strip().isdigit()
    } & abarrotes_items
    keywords = read_keywords(item_ids)
    records = []
    for values in rows[12:]:
        if len(values) < 22 or not values[0].strip():
            continue
        item_id = normalize_item(values[0])
        if not item_id.isdigit() or item_id not in abarrotes_items:
            continue
        promo = promos.get(item_id, {})
        riversand = keywords.get(item_id, {})
        riversand_description = riversand.get("description", "") if isinstance(riversand, dict) else ""
        description = short_description(riversand_description) or inventory.get(item_id, {}).get("item_description") or promo.get("item_desc", "")
        riversand_keywords = riversand.get("keywords", []) if isinstance(riversand, dict) else []
        extracted_keywords = description_keywords(description)
        # Riversand es la asignación editorial; la descripción sólo agrega
        # términos de producto para ampliar cobertura sin duplicados.
        associated_keywords = list(dict.fromkeys(riversand_keywords + extracted_keywords))
        item_description = inventory.get(item_id, {}).get("item_description") or promo.get("item_desc", "") or description
        record = {
            "item": item_id,
            "item_description": item_description,
            "description": description,
            "category": inventory.get(item_id, {}).get("category", "Sin categoría"),
            "subcategory": inventory.get(item_id, {}).get("subcategory", "Sin subcategoría"),
            "exposure": promo.get("visto_en", "Ninguno") or "Ninguno",
            "promo": promo.get("promo_desc", ""),
            "discount": promo.get("pct_ahorro"),
            "keywords": associated_keywords,
            "riversand_keywords": riversand_keywords,
            "description_keywords": extracted_keywords,
            "source": "Promos vigentes" if promo else "Sin cruce en promos vigentes",
            "metrics": {},
        }
        for group, start in GROUPS.items():
            record["metrics"][group] = {
                metric: number(values[start + offset])
                for offset, metric in enumerate(METRICS)
            }
        records.append(record)
    return records


HTML = r'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Borrador | Journey digital de artículos</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<script src="https://cdn.tailwindcss.com"></script>
<style>
body{background:#f5f7fa;color:#182230;font-family:Arial,sans-serif}.sort-btn{border:1px solid #b8c7d9;border-radius:999px;background:#fff;padding:3px 8px;cursor:pointer}.sort-btn:hover{background:#eaf3ff}.card{background:#fff;border:1px solid #d9e1ec;border-radius:12px;box-shadow:0 2px 8px #1b3a5712}.chart{height:300px;position:relative}.table-wrap{max-height:480px;overflow:auto}th{position:sticky;top:0;background:#17365d;color:#fff;z-index:1}td,th{padding:8px 10px;font-size:12px;border-bottom:1px solid #e5eaf0}.kpi{font-size:24px;font-weight:700}.muted{color:#64748b}.positive{color:#087f5b}.negative{color:#b42318}.select{border:1px solid #b8c4d3;border-radius:7px;padding:7px;background:#fff}.tag{border-radius:999px;padding:3px 8px;background:#e8f0fc;font-size:11px}
</style></head><body><main class="max-w-[1600px] mx-auto p-5">
<header class="mb-5"><p class="text-sm text-blue-700 font-bold">BORRADOR · MÉTRICAS DIGITALES</p><h1 class="text-3xl font-bold">Journey digital de artículos</h1><p class="muted mt-1">Adobe Product ID (evar168) · corte TM/TW excluye hoy · integración con Promos Vigentes para exposición Home y LP Despensa</p></header>
<section class="card p-4 mb-5"><div class="flex flex-wrap gap-3 items-end"><label class="text-sm">Categoría<select id="category" class="select block mt-1"><option value="all">Todas</option></select></label><label class="text-sm">Subcategoría<select id="subcategory" class="select block mt-1"><option value="all">Todas</option></select></label><label class="text-sm">Representatividad<select id="exposure" class="select block mt-1"><option value="all">Todas</option><option>Home</option><option>Despensa</option><option>Socio de Negocio</option><option>Ninguno</option></select></label><label class="text-sm">Descuento<select id="discount" class="select block mt-1"><option value="all">Todos</option><option value="yes">Con descuento</option><option value="no">Sin descuento / N/D</option></select></label><label class="text-sm">KW asignada<select id="keyword" class="select block mt-1"><option value="all">Todas</option></select></label><label class="text-sm">Buscar item o descripción<input id="search" class="select block mt-1" placeholder="Item o descripción"></label><label class="text-sm">Buscar por KW<input id="keywordSearch" class="select block mt-1" placeholder="Frase exacta o parcial"></label><button id="reset" class="select bg-slate-100">Limpiar filtros</button></div><p id="coverage" class="muted text-xs mt-3"></p><p class="muted text-xs mt-1">La lista KW combina asignaciones de Riversand con términos relevantes extraídos automáticamente de la descripción corta del inventario.</p></section>
<section class="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3 mb-5" id="kpis"></section>
<section class="grid lg:grid-cols-2 gap-5 mb-5"><div class="card p-4"><h2 class="font-bold">Demanda y disponibilidad por categoría · TM</h2><p class="muted text-xs mb-2">Promedio por artículo: vistas con inventario vs vistas OOS para localizar demanda no servida.</p><div class="chart"><canvas id="searchCategory"></canvas></div></div><div class="card p-4"><h2 class="font-bold">Eficiencia del journey por categoría · TM</h2><p class="muted text-xs mb-2">Promedio por artículo: ATC y conversión para priorizar la intervención.</p><div class="chart"><canvas id="efficiency"></canvas></div></div></section>
<section class="card p-4 mb-5"><div class="flex justify-between gap-2 flex-wrap"><div><h2 class="font-bold">Lectura ejecutiva</h2><p class="muted text-xs">Recomendaciones generadas sobre el corte filtrado.</p></div><span class="tag" id="sample">-</span></div><div id="recommendations" class="grid md:grid-cols-3 gap-3 mt-3"></div></section>
<section class="card p-4 mb-5"><div class="flex justify-between items-center gap-2 flex-wrap"><div><h2 class="font-bold">KW asignadas con mayor intención de búsqueda · TM</h2><p class="muted text-xs mb-2">Promedio de búsquedas por artículo; los filtros afectan este ranking.</p></div><button id="downloadKw" class="sort-btn">Descargar KW CSV</button></div><div class="chart"><canvas id="subcategoryChart"></canvas></div></section>
<section class="card p-4"><div class="flex justify-between items-center mb-2"><div class="flex items-center gap-3"><h2 class="font-bold">Detalle navegable por artículo</h2><button id="downloadItems" class="sort-btn">Descargar detalle CSV</button></div><div class="flex flex-wrap gap-2 items-center text-xs"><span class="muted">Ordenar:</span><button class="sort-btn" onclick="sortTable('detail','item')">Item ↕</button><button class="sort-btn" onclick="sortTable('detail','views')">TM Views ↕</button><button class="sort-btn" onclick="sortTable('detail','searches')">TM Búsq. ↕</button></div><span class="muted text-xs">Dos cortes: TM y TW · KW Riversand + términos extraídos de descripción · exposición desde Promos Vigentes</span></div><div class="table-wrap"><table class="w-full"><thead><tr><th>Item</th><th>Item Desc</th><th>Descripción corta</th><th>Categoría</th><th>Subcategoría</th><th>KW asociadas</th><th>KW Riversand</th><th>KW descripción</th><th>% descuento</th><th>Exposición revisada</th><th>Promo</th><th>TM Views</th><th>TM Búsq.</th><th>TM OOS %</th><th>TM ATC</th><th>TM Conv.</th><th>TW Views</th><th>TW Búsq.</th><th>TW OOS %</th><th>TW ATC</th><th>TW Conv.</th></tr></thead><tbody id="detail"></tbody></table></div></section><section class="card p-4"><div class="flex justify-between items-center mb-2"><h2 class="font-bold">Cobertura por KW extraída de descripción</h2><div class="flex flex-wrap gap-2 items-center text-xs"><span class="muted">Ordenar:</span><button class="sort-btn" onclick="sortTable('keyword','keyword')">KW ↕</button><button class="sort-btn" onclick="sortTable('keyword','items')">Items ↕</button><button class="sort-btn" onclick="sortTable('keyword','tm_searches')">KW Search TM ↕</button></div><span class="muted text-xs">Sólo términos de producto/atributo de la descripción filtrada · conteos DISTINCT por item/categoría/subcategoría</span></div><div class="table-wrap"><table class="w-full"><thead><tr><th>KW asociada</th><th>Origen</th><th>Items distintos con KW</th><th>Categorías distintas</th><th>Subcategorías distintas</th><th>KW Search TM</th><th>KW Search TW</th><th>Search ATC TM</th><th>Search ATC TW</th><th>Impresiones TM</th><th>Impresiones TW</th><th>Exposición revisada</th></tr></thead><tbody id="keywordSummary"></tbody></table></div></section>
<footer class="muted text-xs mt-5">Fuente: Insights Item - Product ID (evar168).csv · Métricas TM/TW/ TY según encabezados Adobe · La representatividad depende del cruce actual de Promos Vigentes y no implica atribución causal.</footer>
</main><script>const DATA=__DATA__; const KW_SEARCH=__KW_SEARCH__;
const $=id=>document.getElementById(id); const normalizeKeyword=v=>String(v??'').normalize('NFKD').split('').filter(c=>c.charCodeAt(0)<128).join('').split(' ').filter(Boolean).join(' ').toLowerCase(); let charts={}; const tableSort={detail:{key:'views',dir:-1},keyword:{key:'tm_searches',dir:-1}}; function sortTable(table,key){const state=tableSort[table];state.dir=state.key===key?-state.dir:(key==='item'||key==='keyword'?1:-1);state.key=key;render();}
const fmt=n=>Number(n||0).toLocaleString('es-MX',{maximumFractionDigits:0}); const pct=n=>`${(Number(n||0)*100).toFixed(1)}%`; const ratio=(a,b)=>b?((a-b)/b):null;
function options(id,values){const el=$(id); [...new Set(values.filter(Boolean))].sort((a,b)=>a.localeCompare(b,'es')).forEach(v=>el.insertAdjacentHTML('beforeend',`<option value="${esc(v)}">${esc(v)}</option>`));} function esc(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function filtered(){const c=$('category').value,s=$('subcategory').value,e=$('exposure').value,k=$('keyword').value,d=$('discount').value,q=$('search').value.toLowerCase(),kq=$('keywordSearch').value.toLowerCase();return DATA.filter(x=>(c==='all'||x.category===c)&&(s==='all'||x.subcategory===s)&&(e==='all'||x.exposure.split(', ').includes(e)||x.exposure===e)&&(k==='all'||x.keywords.includes(k))&&(d==='all'||(d==='yes'&&x.discount!=null)||(d==='no'&&x.discount==null))&&(!q||`${x.item} ${x.description}`.toLowerCase().includes(q))&&(!kq||x.keywords.some(keyword=>keyword.toLowerCase().includes(kq))));}
function aggregate(rows,g){const m={views:0,in_stock_views:0,oos_views:0,searches:0,atc_rate:0,engagement:0,conversion:0};rows.forEach(x=>Object.keys(m).forEach(k=>m[k]+=x.metrics[g][k]||0));m.atc_rate=rows.length?rows.reduce((a,x)=>a+(x.metrics[g].atc_rate||0)*(x.metrics[g].views||0),0)/Math.max(1,m.views):0;m.conversion=rows.length?rows.reduce((a,x)=>a+(x.metrics[g].conversion||0)*(x.metrics[g].views||0),0)/Math.max(1,m.views):0;m.engagement=rows.length?rows.reduce((a,x)=>a+(x.metrics[g].engagement||0)*(x.metrics[g].views||0),0)/Math.max(1,m.views):0;return m;}
function average(rows,g,key){return rows.length?rows.reduce((sum,x)=>sum+(x.metrics[g][key]||0),0)/rows.length:0;}
function render(){const rows=filtered(),tm=aggregate(rows,'tm'),tw=aggregate(rows,'tw');$('coverage').textContent=`${fmt(rows.length)} artículos · TM/TW/TY excluyen hoy · ${rows.filter(x=>x.source==='Promos vigentes').length} cruzados con Promos Vigentes`;$('sample').textContent=`${fmt(rows.length)} artículos analizados`;const cards=[['Views TM',fmt(tm.views)],['Views TW',fmt(tw.views)],['OOS TM',pct(tm.oos_views/Math.max(1,tm.views))],['Búsquedas TM',fmt(tm.searches)],['ATC TM',pct(tm.atc_rate)],['Conv. TM',pct(tm.conversion)],['Δ Views',pct(ratio(tm.views,tw.views))],['Δ Conv.',pct(ratio(tm.conversion,tw.conversion))]];$('kpis').innerHTML=cards.map(x=>`<div class="card p-3"><div class="muted text-xs">${x[0]}</div><div class="kpi">${x[1]}</div></div>`).join('');drawSearchCategories(rows);drawEfficiency(rows);drawSubcategories(rows);drawRecommendations(tm,tw,rows);drawTable(rows);drawKeywordSummary(rows);}
function drawFunnel(m){charts.funnel?.destroy();charts.funnel=new Chart($('funnel'),{type:'bar',data:{labels:['Vistas','Vistas in-stock','Búsquedas','ATC rate','Conversión'],datasets:[{label:'TM',data:[m.views,m.in_stock_views,m.searches,m.atc_rate*100,m.conversion*100],backgroundColor:['#2563eb','#0e7490','#7c3aed','#f59e0b','#16a34a']}]},options:{responsive:true,maintainAspectRatio:false,indexAxis:'y',plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>c.dataIndex>2?`${c.raw.toFixed(2)}%`:`${fmt(c.raw)}`}}},scales:{x:{beginAtZero:true}}}});}
function categoryGroups(rows){const by={};rows.forEach(x=>{by[x.category]??=[];by[x.category].push(x)});return Object.entries(by).map(([k,v])=>[k,v]).sort((a,b)=>(average(b[1],'tm','in_stock_views')+average(b[1],'tm','oos_views'))-(average(a[1],'tm','in_stock_views')+average(a[1],'tm','oos_views'))).slice(0,12);}
function drawSearchCategories(rows){charts.searchCategory?.destroy();const data=categoryGroups(rows);charts.searchCategory=new Chart($('searchCategory'),{type:'bar',data:{labels:data.map(x=>x[0]),datasets:[{label:'Views In-stock TM (promedio/item)',data:data.map(x=>average(x[1],'tm','in_stock_views')),backgroundColor:'#0e7490'},{label:'Views OOS TM (promedio/item)',data:data.map(x=>average(x[1],'tm','oos_views')),backgroundColor:'#dc2626'}]},options:{responsive:true,maintainAspectRatio:false,indexAxis:'y',plugins:{tooltip:{callbacks:{label:c=>`${c.dataset.label}: ${fmt(c.raw)}`}}},scales:{x:{beginAtZero:true}}}});}
function drawEfficiency(rows){charts.efficiency?.destroy();const data=categoryGroups(rows);charts.efficiency=new Chart($('efficiency'),{type:'bar',data:{labels:data.map(x=>x[0]),datasets:[{label:'ATC TM %',data:data.map(x=>average(x[1],'tm','atc_rate')*100),backgroundColor:'#f59e0b'},{label:'Conversión TM %',data:data.map(x=>average(x[1],'tm','conversion')*100),backgroundColor:'#16a34a'}]},options:{responsive:true,maintainAspectRatio:false,indexAxis:'y',plugins:{tooltip:{callbacks:{label:c=>`${c.dataset.label}: ${c.raw.toFixed(2)}%`}}},scales:{x:{beginAtZero:true}}}});}
function drawSubcategories(rows){charts.subcategory?.destroy();const by={};rows.forEach(x=>{by[x.subcategory]??=[];by[x.subcategory].push(x)});const data=Object.entries(by).map(([k,v])=>[k,average(v,'tm','searches')]).sort((a,b)=>b[1]-a[1]).slice(0,15);charts.subcategory=new Chart($('subcategoryChart'),{type:'bar',data:{labels:data.map(x=>x[0]),datasets:[{label:'Búsquedas TM',data:data.map(x=>x[1]),backgroundColor:'#0e7490'}]},options:{responsive:true,maintainAspectRatio:false,indexAxis:'y',plugins:{legend:{display:false}},scales:{x:{beginAtZero:true}}}});}
function drawRecommendations(tm,tw,rows){const rec=[];const oos=tm.oos_views/Math.max(1,tm.views),dv=ratio(tm.views,tw.views),dc=ratio(tm.conversion,tw.conversion);if(oos>.1)rec.push(['Disponibilidad','OOS concentra '+pct(oos)+' de las vistas TM. Priorizar inventario y sustitutos en Home/Despensa.','negative']);if(dv!==null&&dv<-.1)rec.push(['Demanda','Las vistas TM caen '+pct(dv)+' vs TW. Revisar exposición, búsqueda interna y relevancia de la parrilla.','negative']);if(dc!==null&&dc>0.1)rec.push(['Eficiencia','La conversión mejora '+pct(dc)+' vs TW. Escalar exposición de artículos con inventario disponible.','positive']);if(!rec.length)rec.push(['Control ejecutivo','El corte no presenta alertas materiales con los filtros actuales. Profundizar por subcategoría y representatividad.','positive']);$('recommendations').innerHTML=rec.map(x=>`<div class="p-3 rounded border ${x[2]==='negative'?'bg-red-50 border-red-200':'bg-green-50 border-green-200'}"><b>${x[0]}</b><p class="text-sm mt-1">${x[1]}</p></div>`).join('');}
function drawTable(rows){const state=tableSort.detail;const sorted=[...rows].sort((a,b)=>{const av=state.key==='item'?String(a.item||''):state.key==='views'?(a.metrics.tm.views||0):(a.metrics.tm.searches||0);const bv=state.key==='item'?String(b.item||''):state.key==='views'?(b.metrics.tm.views||0):(b.metrics.tm.searches||0);const cmp=typeof av==='string'?av.localeCompare(bv,'es',{numeric:true}):av-bv;return state.dir*cmp}).slice(0,100);$('detail').innerHTML=sorted.map(x=>{const t=x.metrics.tm,w=x.metrics.tw;return `<tr><td>${esc(x.item)}</td><td>${esc(x.item_description||'-')}</td><td>${esc(x.description||'-')}</td><td>${esc(x.category)}</td><td>${esc(x.subcategory)}</td><td>${esc(x.keywords.join(', ')||'-')}</td><td>${esc(x.riversand_keywords.join(', ')||'-')}</td><td>${esc(x.description_keywords.join(', ')||'-')}</td><td>${x.discount==null?'N/D':pct(Number(x.discount)||0)}</td><td>${esc(x.exposure)}</td><td>${esc(x.promo||'-')}</td><td>${fmt(t.views)}</td><td>${fmt(t.searches)}</td><td>${pct(t.oos_views/Math.max(1,t.views))}</td><td>${pct(t.atc_rate)}</td><td>${pct(t.conversion)}</td><td>${fmt(w.views)}</td><td>${fmt(w.searches)}</td><td>${pct(w.oos_views/Math.max(1,w.views))}</td><td>${pct(w.atc_rate)}</td><td>${pct(w.conversion)}</td></tr>`}).join('');}
function drawKeywordSummary(rows){const assigned={};rows.forEach(x=>x.keywords.forEach(k=>{assigned[k]??=[];assigned[k].push(x)}));const records=Object.keys(assigned).map(keyword=>{const s=KW_SEARCH[normalizeKeyword(keyword)]||{},items=assigned[keyword]||[];return {keyword,origin:'Descripción',items:new Set(items.map(x=>x.item)).size,categories:new Set(items.map(x=>x.category)).size,subcategories:new Set(items.map(x=>x.subcategory)).size,tm_searches:s.tm_searches||0,tw_searches:s.tw_searches||0,tm_atc:s.tm_atc||0,tw_atc:s.tw_atc||0,tm_impressions:s.tm_impressions||0,tw_impressions:s.tw_impressions||0,landings:new Set(items.filter(x=>x.exposure!=='Ninguno').map(x=>x.exposure)).size};});const state=tableSort.keyword;records.sort((a,b)=>{const av=state.key==='keyword'?a.keyword:a[state.key],bv=state.key==='keyword'?b.keyword:b[state.key],cmp=typeof av==='string'?av.localeCompare(bv,'es',{numeric:true}):av-bv;return state.dir*cmp});$('keywordSummary').innerHTML=records.slice(0,500).map(r=>`<tr><td>${esc(r.keyword)}</td><td>${esc(r.origin)}</td><td>${fmt(r.items)}</td><td>${fmt(r.categories)}</td><td>${fmt(r.subcategories)}</td><td>${fmt(r.tm_searches)}</td><td>${fmt(r.tw_searches)}</td><td>${pct(r.tm_atc)}</td><td>${pct(r.tw_atc)}</td><td>${fmt(r.tm_impressions)}</td><td>${fmt(r.tw_impressions)}</td><td>${fmt(r.landings)} con landing</td></tr>`).join('');}
function downloadTableCsv(tableId,filename){const table=$(tableId).closest('section').querySelector('table');const rows=[...table.querySelectorAll('tr')].map(row=>[...row.cells].map(cell=>cell.innerText.replace(/\s+/g,' ').trim()));const csv=rows.map(row=>row.map(value=>`"${String(value).replace(/"/g,'""')}"`).join(',')).join('\n');const blob=new Blob(['\\ufeff'+csv],{type:'text/csv;charset=utf-8'});const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download=filename;link.click();URL.revokeObjectURL(link.href);}options('category',DATA.map(x=>x.category));options('subcategory',DATA.map(x=>x.subcategory));options('keyword',DATA.flatMap(x=>x.keywords));['category','subcategory','exposure','keyword','discount','search','keywordSearch'].forEach(id=>$(id).addEventListener(['search','keywordSearch'].includes(id)?'input':'change',render));$('category').addEventListener('change',()=>{const c=$('category').value;$('subcategory').innerHTML='<option value="all">Todas</option>';options('subcategory',DATA.filter(x=>c==='all'||x.category===c).map(x=>x.subcategory));render();});$('reset').onclick=()=>{['category','subcategory','exposure','keyword','discount'].forEach(id=>$(id).value='all');$('search').value='';$('keywordSearch').value='';render();};$('downloadItems').onclick=()=>downloadTableCsv('detail','journey_detalle.csv');$('downloadKw').onclick=()=>downloadTableCsv('keywordSummary','kw_search_resumen.csv');render();</script></body></html>'''


def main(team_key: str) -> None:
    global INVENTORY_PATH, PROMOS_PATH, OUTPUT
    INVENTORY_PATH = Path(str(INVENTORY_PATH).format(team_key=team_key))
    PROMOS_PATH = Path(str(PROMOS_PATH).format(team_key=team_key))
    OUTPUT = Path(str(OUTPUT).format(team_key=team_key))
    records = read_rows()
    if len(records) > 5000:
        records.sort(key=lambda row: row.get('metrics', {}).get('tm', {}).get('views', 0), reverse=True)
        records = records[:5000]
    search_keywords = read_search_keywords()
    relevant_keywords = {keyword for row in records for keyword in row.get('keywords', [])}
    search_keywords = {keyword: value for keyword, value in search_keywords.items() if keyword in {normalize_keyword(item) for item in relevant_keywords}}
    html = HTML.replace("__DATA__", json.dumps(records, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__KW_SEARCH__", json.dumps(search_keywords, ensure_ascii=False, separators=(",", ":")))
    OUTPUT.write_text(html, encoding="utf-8")
    print(f"OK {OUTPUT} · {len(records):,} filas · {len(search_keywords):,} KW Search · {sum(r['source'] == 'Promos vigentes' for r in records):,} cruzadas")


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python build_journey.py <team_key>")
    main(sys.argv[1])
