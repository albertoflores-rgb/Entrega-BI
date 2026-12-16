from pathlib import Path
import re

path = Path('build_digital_metrics_draft.py')
source = path.read_text(encoding='utf-8')

source = source.replace(
    '<h2 class="font-bold">Detalle navegable por artículo</h2><span',
    '<h2 class="font-bold">Detalle navegable por artículo</h2><div class="flex flex-wrap gap-2 items-center text-xs"><span class="muted">Ordenar:</span><button class="sort-btn" onclick="sortTable(\'detail\',\'item\')">Item ↕</button><button class="sort-btn" onclick="sortTable(\'detail\',\'views\')">TM Views ↕</button><button class="sort-btn" onclick="sortTable(\'detail\',\'searches\')">TM Búsq. ↕</button></div><span',
)
source = source.replace(
    '<h2 class="font-bold">Cobertura por KW asignada</h2><span',
    '<h2 class="font-bold">Cobertura por KW asignada</h2><div class="flex flex-wrap gap-2 items-center text-xs"><span class="muted">Ordenar:</span><button class="sort-btn" onclick="sortTable(\'keyword\',\'keyword\')">KW ↕</button><button class="sort-btn" onclick="sortTable(\'keyword\',\'items\')">Items ↕</button><button class="sort-btn" onclick="sortTable(\'keyword\',\'tm_searches\')">KW Search TM ↕</button></div><span',
)
source = source.replace(
    'body{background:#f5f7fa;color:#182230;font-family:Arial,sans-serif}.card{',
    'body{background:#f5f7fa;color:#182230;font-family:Arial,sans-serif}.sort-btn{border:1px solid #b8c7d9;border-radius:999px;background:#fff;padding:3px 8px;cursor:pointer}.sort-btn:hover{background:#eaf3ff}.card{',
)

detail = '''function drawTable(rows){const state=tableSort.detail;const sorted=[...rows].sort((a,b)=>{const av=state.key==='item'?String(a.item||''):state.key==='views'?(a.metrics.tm.views||0):(a.metrics.tm.searches||0);const bv=state.key==='item'?String(b.item||''):state.key==='views'?(b.metrics.tm.views||0):(b.metrics.tm.searches||0);const cmp=typeof av==='string'?av.localeCompare(bv,'es',{numeric:true}):av-bv;return state.dir*cmp}).slice(0,100);$('detail').innerHTML=sorted.map(x=>{const t=x.metrics.tm,w=x.metrics.tw;return `<tr><td>${esc(x.item)}</td><td>${esc(x.description||'-')}</td><td>${esc(x.category)}</td><td>${esc(x.subcategory)}</td><td>${esc(x.keywords.join(', ')||'-')}</td><td>${esc(x.riversand_keywords.join(', ')||'-')}</td><td>${esc(x.description_keywords.join(', ')||'-')}</td><td>${x.discount==null?'N/D':pct(Number(x.discount)||0)}</td><td>${esc(x.exposure)}</td><td>${esc(x.promo||'-')}</td><td>${fmt(t.views)}</td><td>${fmt(t.searches)}</td><td>${pct(t.oos_views/Math.max(1,t.views))}</td><td>${pct(t.atc_rate)}</td><td>${pct(t.conversion)}</td><td>${fmt(w.views)}</td><td>${fmt(w.searches)}</td><td>${pct(w.oos_views/Math.max(1,w.views))}</td><td>${pct(w.atc_rate)}</td><td>${pct(w.conversion)}</td></tr>`}).join('');}'''
keyword = '''function drawKeywordSummary(rows){const assigned={};rows.forEach(x=>x.keywords.forEach(k=>{assigned[k]??=[];assigned[k].push(x)}));const records=Object.keys(assigned).map(keyword=>{const s=KW_SEARCH[keyword]||{},items=assigned[keyword]||[];return {keyword,origin:(()=>{const r=items.some(x=>x.riversand_keywords.some(k=>k.toLowerCase()===keyword.toLowerCase())),d=items.some(x=>x.description_keywords.some(k=>k.toLowerCase()===keyword.toLowerCase()));return r&&d?'Riversand + descripción':r?'Riversand':'Descripción'})(),items:new Set(items.map(x=>x.item)).size,categories:new Set(items.map(x=>x.category)).size,subcategories:new Set(items.map(x=>x.subcategory)).size,tm_searches:s.tm_searches||0,tw_searches:s.tw_searches||0,tm_atc:s.tm_atc||0,tw_atc:s.tw_atc||0,tm_impressions:s.tm_impressions||0,tw_impressions:s.tw_impressions||0,landings:new Set(items.filter(x=>x.exposure!=='Ninguno').map(x=>x.exposure)).size};});const state=tableSort.keyword;records.sort((a,b)=>{const av=state.key==='keyword'?a.keyword:a[state.key],bv=state.key==='keyword'?b.keyword:b[state.key],cmp=typeof av==='string'?av.localeCompare(bv,'es',{numeric:true}):av-bv;return state.dir*cmp});$('keywordSummary').innerHTML=records.slice(0,500).map(r=>`<tr><td>${esc(r.keyword)}</td><td>${esc(r.origin)}</td><td>${fmt(r.items)}</td><td>${fmt(r.categories)}</td><td>${fmt(r.subcategories)}</td><td>${fmt(r.tm_searches)}</td><td>${fmt(r.tw_searches)}</td><td>${pct(r.tm_atc)}</td><td>${pct(r.tw_atc)}</td><td>${fmt(r.tm_impressions)}</td><td>${fmt(r.tw_impressions)}</td><td>${fmt(r.landings)} con landing</td></tr>`).join('');}'''

source, detail_count = re.subn(r'function drawTable\(rows\)\{.*?\}\nfunction drawKeywordSummary', detail + '\nfunction drawKeywordSummary', source, count=1)
if detail_count != 1:
    raise SystemExit('No se encontró drawTable')
source, keyword_count = re.subn(r'function drawKeywordSummary\(rows\)\{.*?\}\noptions\(\'category\'', keyword + "\noptions('category'", source, count=1)
if keyword_count != 1:
    raise SystemExit('No se encontró drawKeywordSummary')

source = source.replace(
    "const $=id=>document.getElementById(id); let charts={};",
    "const $=id=>document.getElementById(id); let charts={}; const tableSort={detail:{key:'views',dir:-1},keyword:{key:'tm_searches',dir:-1}}; function sortTable(table,key){const state=tableSort[table];state.dir=state.key===key?-state.dir:(key==='item'||key==='keyword'?1:-1);state.key=key;render();}",
)
path.write_text(source, encoding='utf-8')
print('OK')
