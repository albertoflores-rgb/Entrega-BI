// ===== Historico Mensual 2025+2026 -- Equipos E-Catman (mini-app FastAPI + DuckDB) =====
const PALETTE = [
  '#0053e2', '#ea1100', '#2a8703', '#ffc220', '#7a3ffe', '#00a3a1',
  '#ff7a00', '#5b6675', '#c2185b', '#00838f',
];
const MONTH_LABELS = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
const PLAN_GROWTH = { stretch: 50, business: 32.8 };
const FLAT_SCENARIO_INFLATION = 4;
const FLAT_SCENARIO_ELASTICITY = -1;
const RECOMMENDED_COST_IMPROVEMENT = 5;
const DIRECT_PRICE_DISCOUNT = 5;

const state = {
  team: '',
  level: 'categoria',
  view: 'grafica',  // 'grafica' | 'tabla' -- tabla de metricas mensuales (precio/costo/margen/CR/MoM/share)
  selected: new Set(),
  metric: 'pesos',
  canal: 'total',
  catFilter: '',
  subcatFilter: '',
  search: '',
  tableEntity: null,  // key de la entidad elegida para la tabla de metricas
  currentEntities: [],  // ultima lista de entidades del picker (para Seleccionar todo/Borrar seleccion, sin re-fetch)
  currentTableEntity: null,  // entity object completo de la tabla de metricas (para el forecast)
  chart: null,
  forecastChart: null,
  utility2027Chart: null,
  utility2027Metric: 'utilidad',
  forecastMetric: 'utilidad',  // 'pesos' | 'pzas' | 'utilidad' -- metrica de la grafica de proyeccion
  scenarioVisibility: { base: true, recommended: true },
  summarySort: { key: 'total_2026', direction: 'desc' },
  nMonths2026: 0,
};

function fmtMoney(v) {
  return '$' + Math.round(v).toLocaleString('es-MX');
}
function roundChartValue(value) {
  return Math.round(value * 100) / 100;
}

function reference2026Series(entity) {
  return entity.y2026.map((value, index) =>
    value === null || value === undefined ? entity.y2025[index] : value
  );
}

function buildPlanSeries(entity, annualGrowthPct) {
  // El forecast de BI sólo define el objetivo anual. La distribución mensual
  // conserva la estacionalidad de la referencia 2026; enero no lleva un
  // crecimiento artificial (el viejo +25% era únicamente una referencia).
  const reference = reference2026Series(entity);
  const referenceTotal = reference.reduce((sum, value) => sum + (value || 0), 0);
  if (!referenceTotal) return reference.map(() => null);
  const annualTarget = referenceTotal * (1 + annualGrowthPct / 100);
  return reference.map(value => roundChartValue(annualTarget * (value || 0) / referenceTotal));
}

function planTotal(entity, annualGrowthPct) {
  const reference = reference2026Series(entity);
  const referenceTotal = reference.reduce((sum, value) => sum + (value || 0), 0);
  return referenceTotal * (1 + annualGrowthPct / 100);
}

function flatScenario(entity, metric, inflationPct = FLAT_SCENARIO_INFLATION, elasticity = FLAT_SCENARIO_ELASTICITY) {
  const reference = reference2026Series(entity);
  let ty = 0;
  let ly = 0;
  entity.y2026.forEach((value, index) => {
    if (value !== null && value !== undefined) {
      ty += value || 0;
      ly += entity.y2025[index] || 0;
    }
  });
  const trendFactor = ly ? ty / ly : 1;
  const priceFactor = 1 + inflationPct / 100;
  const demandFactor = Math.pow(priceFactor, elasticity);
  const valueFactor = metric === 'pzas' ? demandFactor : priceFactor * demandFactor;
  return {
    data: reference.map(value => roundChartValue((value || 0) * trendFactor * valueFactor)),
    trendPct: (trendFactor - 1) * 100,
    demandPct: (demandFactor - 1) * 100,
    valuePct: (valueFactor - 1) * 100,
  };
}

function flatScenarioLabel(scenario) {
  const trend = `${scenario.trendPct >= 0 ? '+' : ''}${scenario.trendPct.toFixed(1)}% tendencia`;
  const value = `${scenario.valuePct >= 0 ? '+' : ''}${scenario.valuePct.toFixed(1)}% venta`;
  return `Escenario plano vs 2026 (${trend}, inflación +${FLAT_SCENARIO_INFLATION}%, elasticidad ${FLAT_SCENARIO_ELASTICITY}, ${value})`;
}

function tooltipLabel(context) {
  const value = context.parsed.y;
  if (value === null || value === undefined) return `${context.dataset.label}: s/d`;
  if (context.dataset.yAxisID === 'y1') return `${context.dataset.label}: ${value.toFixed(1)}%`;

  const quantity = context.dataset.quantitySeries?.[context.dataIndex];
  const pesos = context.dataset.pesosSeries?.[context.dataIndex];
  const lines = [state.metric === 'pesos'
    ? `${context.dataset.label} — Venta: ${fmtMoney(value)}`
    : `${context.dataset.label} — Qty: ${Math.round(value).toLocaleString('es-MX')}`];
  if (state.metric === 'pesos' && quantity !== null && quantity !== undefined) {
    lines.push(`Qty: ${Math.round(quantity).toLocaleString('es-MX')}`);
  }
  if (state.metric !== 'pesos' && pesos !== null && pesos !== undefined) {
    lines.push(`Venta: ${fmtMoney(pesos)}`);
  }

  const ly = context.dataset.lyReference?.[context.dataIndex];
  if (ly !== null && ly !== undefined) {
    const growth = ly ? ((value - ly) / ly) * 100 : null;
    lines[0] += ` (${growth === null ? 's/d vs LY' : `${growth >= 0 ? '+' : ''}${growth.toFixed(1)}% vs LY`})`;
  }
  return lines;
}

function fmtVal(metric, v) {
  return metric === 'pesos' ? fmtMoney(v) : Math.round(v).toLocaleString('es-MX');
}

// ===== Exportar a CSV (pedido explicito de Alberto 07-sep-2026: "boton
// para descargar en csv los ejercicios en tabla que se generen") =====
// Un solo helper generico y reusable (DRY) que lee CUALQUIER <table> del
// DOM por su id y arma el CSV a partir de las celdas ya renderizadas --
// asi no hay que duplicar la logica de formato en cada tabla (resumen,
// Tabla de Datos, simulador de elasticidad). El texto se limpia de HTML
// (badges de color, saltos de linea) y se escapa para CSV valido.
function cellToCsvValue(cell) {
  let text = (cell.innerText || cell.textContent || '').trim().replace(/\s+/g, ' ');
  if (text.includes(',') || text.includes('"') || text.includes('\n')) {
    text = '"' + text.replace(/"/g, '""') + '"';
  }
  return text;
}

function tableToCsv(table) {
  return Array.from(table.querySelectorAll('tr')).map(row =>
    Array.from(row.querySelectorAll('th, td')).map(cellToCsvValue).join(',')
  ).join('\r\n');
}

function triggerCsvDownload(csvContent, filenamePrefix) {
  const ts = new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-');
  const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' });  // BOM para acentos en Excel
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${filenamePrefix}_${ts}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function downloadTableCsv(tableId, filenamePrefix) {
  const table = document.getElementById(tableId);
  if (!table || !table.querySelector('tr')) {
    alert('No hay datos en esta tabla todavia -- selecciona una entidad primero.');
    return;
  }
  triggerCsvDownload(tableToCsv(table), filenamePrefix);
}

async function api(path, params) {
  const url = new URL(path, window.location.origin);
  Object.entries(params || {}).forEach(([k, v]) => { if (v !== null && v !== undefined && v !== '') url.searchParams.set(k, v); });
  const res = await fetch(url);
  return res.json();
}

function setActiveLevelBtn() {
  document.querySelectorAll('#levelBtns .btn').forEach(b => b.classList.toggle('active', b.dataset.level === state.level));
}

function setActiveViewBtn() {
  document.querySelectorAll('#viewBtns .btn').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));
}

/** Dispatcher unico -- todo el codigo que antes llamaba renderChart() tras
 * un cambio de seleccion/filtro ahora llama esto, para que la vista Tabla
 * se mantenga sincronizada sin duplicar cada handler (DRY). */
async function renderCurrentView() {
  if (state.level === 'total_negocio') {
    await renderTotalChart();
  } else if (state.level === 'squad') {
    await renderSquadChart();
  } else if (state.view === 'tabla') {
    await renderMetricsTable();
  } else {
    await renderChart();
  }
}

async function populateTeamSelect() {
  const teams = await api('/api/teams', {});
  const sel = document.getElementById('teamSelect');
  sel.innerHTML = teams.map(t => `<option value="${t.key}">${t.label} (${t.owner})</option>`).join('');
  state.team = teams[0].key;
}

async function populateCatFilter() {
  const cats = await api('/api/entities', { team: state.team, level: 'categoria' });
  const sel = document.getElementById('catFilter');
  sel.innerHTML = '<option value="">Todas</option>' + cats.map(c => `<option value="${c.key}">${c.label}</option>`).join('');
}

async function populateSubcatFilter() {
  const sel = document.getElementById('subcatFilter');
  if (!state.catFilter) { sel.innerHTML = '<option value="">Todas</option>'; return; }
  const subs = await api('/api/entities', { team: state.team, level: 'subcategoria', cat_filter: state.catFilter });
  sel.innerHTML = '<option value="">Todas</option>' + subs.map(s => `<option value="${s.key}">${s.label}</option>`).join('');
}

async function buildPicker() {
  const box = document.getElementById('picker');
  const hint = document.getElementById('pickerHint');
  const level = state.level;

  if (level === 'squad' || level === 'total_negocio') {
    document.getElementById('catFilterWrap').style.display = 'none';
    document.getElementById('subcatFilterWrap').style.display = 'none';
    document.getElementById('searchWrap').style.display = 'none';
    document.getElementById('worstWrap').style.display = 'none';
    document.getElementById('picker').parentElement.parentElement.style.display = '';
    const squadData = await api('/api/squad_series', { metric: state.metric, canal: state.canal });
    state.currentEntities = Object.entries(squadData).map(([key, value]) => ({ key, label: value.label }));
    hint.textContent = level === 'total_negocio'
      ? 'Squads incluidos en Total negocio:'
      : 'Squads:';
    if (state.selected.size === 0) state.currentEntities.forEach(entity => state.selected.add(entity.key));
    renderPickerCheckboxes();
    return;
  }

  document.getElementById('picker').parentElement.parentElement.style.display = '';
  document.getElementById('catFilterWrap').style.display = (level === 'subcategoria' || level === 'item') ? 'block' : 'none';
  document.getElementById('subcatFilterWrap').style.display = level === 'item' ? 'block' : 'none';
  document.getElementById('searchWrap').style.display = (level === 'item') ? 'block' : 'none';
  document.getElementById('worstWrap').style.display = level === 'item' ? 'block' : 'none';

  const entities = await api('/api/entities', {
    team: state.team, level, cat_filter: state.catFilter || null, subcat_filter: state.subcatFilter || null, search: state.search || null,
  });
  state.currentEntities = entities;
  const hintText = {
    categoria: 'Categorías (todas seleccionadas por default):',
    subcategoria: 'Subcategorías (top 5 por venta seleccionadas):',
    item: `Ítems (${entities.length} encontrados, máx. 200):`,
  };
  hint.textContent = hintText[level];

  if (state.selected.size === 0 && level !== 'item') entities.forEach(e => state.selected.add(e.key));
  if (state.selected.size === 0 && level === 'item') entities.slice(0, 5).forEach(e => state.selected.add(e.key));

  renderPickerCheckboxes();
}

/** Redibuja SOLO los checkboxes del picker a partir de state.currentEntities
 * (sin volver a pegarle a /api/entities) -- usado tanto por buildPicker()
 * como por los botones "Seleccionar todo"/"Borrar seleccion" (DRY, evita
 * un fetch de red innecesario cuando la lista de entidades no cambio). */
async function loadWorstItems() {
  if (state.level !== 'item') return;
  const button = document.getElementById('loadWorstItems');
  button.disabled = true;
  button.textContent = 'Cargando...';
  try {
    const items = await api('/api/worst_items', {
      team: state.team, cat_filter: state.catFilter || null,
      subcat_filter: state.subcatFilter || null, limit: 20,
    });
    state.currentEntities = items.map(item => ({
      key: item.key,
      label: `${item.label} (${item.growth >= 0 ? '+' : ''}${(item.growth * 100).toFixed(1)}% YoY)`,
    }));
    state.selected = new Set(items.map(item => item.key));
    state.tableEntity = items[0]?.key || null;
    renderPickerCheckboxes();
    await renderCurrentView();
  } finally {
    button.disabled = false;
    button.textContent = 'Cargar peores desempeños';
  }
}
function renderPickerCheckboxes() {
  const box = document.getElementById('picker');
  const entities = state.currentEntities;
  box.innerHTML = entities.map(e => `
    <label class="flex items-center gap-2 text-xs py-1 cursor-pointer">
      <input type="checkbox" data-key="${e.key}" ${state.selected.has(e.key) ? 'checked' : ''}>
      <span class="truncate">${e.label}</span>
    </label>`).join('') || '<p class="text-xs text-gray-400 p-2">Sin coincidencias.</p>';
  wireCheckboxes(box);
}

/** Seleccionar todo / Borrar seleccion -- pedido explicito de Alberto
 * 07-sep-2026, aplican sobre la lista ACTUALMENTE filtrada del picker
 * (respeta el filtro de categoria/subcategoria/busqueda vigente), no
 * sobre todo el universo sin filtrar. */
function selectAllEntities(event) {
  event?.preventDefault();
  const entities = [...state.currentEntities];
  entities.forEach(e => state.selected.add(e.key));
  renderPickerCheckboxes();
  void renderCurrentView();
}

function clearAllEntities(event) {
  event?.preventDefault();
  state.selected = new Set();
  renderPickerCheckboxes();
  void renderCurrentView();
}

function wireCheckboxes(box) {
  box.querySelectorAll('input[type="checkbox"]').forEach(cb => {
    cb.addEventListener('change', () => {
      if (cb.checked) {
        state.selected.add(cb.dataset.key);
        // Al marcar un nuevo item (ej. resultado de una busqueda), la
        // Tabla de Datos salta a mostrarlo de una vez -- antes se
        // quedaba pegada en lo que fuera el primer item seleccionado
        // previamente, forzando al usuario a cambiarlo a mano en el
        // dropdown "Entidad para la tabla" (detectado en QA 07-sep-2026).
        state.tableEntity = cb.dataset.key;
      } else {
        state.selected.delete(cb.dataset.key);
      }
      renderCurrentView();
    });
  });
}

function getSeriesDataForCurrentLevel(keys, callback) {
  const params = { team: state.team, level: state.level, keys: keys.join(','), canal: state.canal };
  // Pintar primero la métrica elegida. Los auxiliares del tooltip llegan
  // después para no bloquear la primera carga con tres consultas pesadas.
  api('/api/series', { ...params, metric: state.metric }).then(data => {
    callback(data, {}, {});
    Promise.all([
      api('/api/series', { ...params, metric: 'pzas' }),
      api('/api/series', { ...params, metric: 'pesos' }),
    ]).then(([quantityData, pesosData]) => callback(data, quantityData, pesosData));
  });
}

async function renderChart() {
  const keys = [...state.selected];
  if (!keys.length) { renderChartWithData({}, keys); return; }
  getSeriesDataForCurrentLevel(keys, (data, quantityData, pesosData) => renderChartWithData(data, keys, quantityData, pesosData));
}

function aggregateSeries(data, keys) {
  if (!keys.length) return null;
  const first = data[keys[0]];
  if (!first) return null;
  const sumArrays = field => first[field].map((_, index) => {
    const values = keys.map(key => data[key]?.[field]?.[index]).filter(value => value !== null && value !== undefined);
    return values.length ? values.reduce((sum, value) => sum + value, 0) : null;
  });
  const y2025 = sumArrays('y2025');
  const y2026 = sumArrays('y2026');
  const total_2025 = y2025.reduce((sum, value) => sum + (value || 0), 0);
  const total_2026 = y2026.reduce((sum, value) => sum + (value || 0), 0);
  return { label: 'Total negocio', y2025, y2026, total_2025, total_2026 };
}

function aggregateAuxSeries(data, keys) {
  return aggregateSeries(data, keys);
}

function loadSquadSeries(callback) {
  const params = { canal: state.canal };
  // Igual que en la vista de categorías: mostrar primero y completar los
  // auxiliares de tooltip después, evitando bloquear el click en Squad.
  api('/api/squad_series', { ...params, metric: state.metric }).then(data => {
    callback(data, {}, {});
    Promise.all([
      api('/api/squad_series', { ...params, metric: 'pzas' }),
      api('/api/squad_series', { ...params, metric: 'pesos' }),
    ]).then(([quantityData, pesosData]) => callback(data, quantityData, pesosData));
  });
}

async function renderTotalChart() {
  const selectedKeys = [...state.selected];
  const render = (data, quantityData, pesosData) => {
  const d = aggregateSeries(data, selectedKeys);
  if (!d) {
    if (state.chart) state.chart.destroy();
    document.getElementById('summaryBody').innerHTML = '<tr><td class="px-3 py-2 text-gray-400" colspan="6">Selecciona al menos un squad.</td></tr>';
    return;
  }
  const quantity = aggregateAuxSeries(quantityData, selectedKeys);
  const pesos = aggregateAuxSeries(pesosData, selectedKeys);
  if (!d) {
    if (state.chart) state.chart.destroy();
    document.getElementById('summaryBody').innerHTML = '<tr><td class="px-3 py-2 text-gray-400" colspan="6">Selecciona al menos un squad.</td></tr>';
    return;
  }
  const stretchPlan = buildPlanSeries(d, PLAN_GROWTH.stretch);
  const businessPlan = buildPlanSeries(d, PLAN_GROWTH.business);
  const flat = flatScenario(d, state.metric);
  if (state.chart) state.chart.destroy();
  state.chart = new Chart(document.getElementById('chart').getContext('2d'), {
    type: 'line',
    data: { labels: MONTH_LABELS, datasets: [
      { label: '2025', data: d.y2025, quantitySeries: quantity?.y2025, pesosSeries: pesos?.y2025, borderColor: '#5b6675', backgroundColor: '#5b6675', borderWidth: 2, pointRadius: 3, tension: 0.2 },
      { label: '2026 YTD', data: d.y2026, quantitySeries: quantity?.y2026, pesosSeries: pesos?.y2026, lyReference: d.y2025, borderColor: '#0053e2', backgroundColor: '#0053e2', borderWidth: 3, pointRadius: 3, tension: 0.2 },
      { label: 'Stretch plan 2027 +50%', data: stretchPlan, lyReference: reference2026Series(d), borderColor: '#ea1100', backgroundColor: '#ea1100', borderWidth: 2, borderDash: [8, 4], pointRadius: 3, tension: 0.2 },
      { label: 'Business plan 2027 +32.8%', data: businessPlan, lyReference: reference2026Series(d), borderColor: '#2a8703', backgroundColor: '#2a8703', borderWidth: 2, borderDash: [8, 4], pointRadius: 3, tension: 0.2 },
      { label: flatScenarioLabel(flat), scenarioKey: 'base', hidden: !state.scenarioVisibility.base, data: flat.data, lyReference: reference2026Series(d), borderColor: '#7a3ffe', backgroundColor: '#7a3ffe', borderWidth: 2.5, borderDash: [2, 5], pointRadius: 3, tension: 0.2 },
    ]},
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      scales: { y: { ticks: { callback: v => fmtVal(state.metric, v) }, title: { display: true, text: state.metric === 'pesos' ? 'Pesos $' : 'Piezas' } } },
      plugins: { legend: { position: 'bottom' }, tooltip: { callbacks: { label: tooltipLabel } } },
    },
  });
  document.getElementById('summaryBody').innerHTML = `<tr>
    <td class="px-3 py-1.5 text-left">Total negocio</td>
    <td class="px-3 py-1.5 text-right font-mono">${fmtVal(state.metric, d.total_2025)}</td>
    <td class="px-3 py-1.5 text-right font-mono">${fmtVal(state.metric, d.total_2026)}</td>
    <td class="px-3 py-1.5 text-right font-mono">${fmtVal(state.metric, planTotal(d, PLAN_GROWTH.stretch))}</td>
    <td class="px-3 py-1.5 text-right font-mono">${fmtVal(state.metric, planTotal(d, PLAN_GROWTH.business))}</td>
    <td class="px-3 py-1.5 text-right">+50.0% / +32.8% vs 2026<br><span class="text-purple-700">Plano: ${flat.valuePct >= 0 ? '+' : ''}${flat.valuePct.toFixed(1)}% vs 2026</span></td></tr>`;
  };
  loadSquadSeries(render);
}

async function renderSquadChart() {
  loadSquadSeries((data, quantityData, pesosData) => {
    renderChartWithData(data, [...state.selected], quantityData, pesosData);
  });
}

function summarySortValue(row, key) {
  if (key === 'stretch') return planTotal(row, PLAN_GROWTH.stretch);
  if (key === 'business') return planTotal(row, PLAN_GROWTH.business);
  return row[key];
}

function compareSummaryValues(a, b, key) {
  const left = summarySortValue(a, key);
  const right = summarySortValue(b, key);
  if (left === null || left === undefined) return right === null || right === undefined ? 0 : 1;
  if (right === null || right === undefined) return -1;
  if (key === 'label') return String(left).localeCompare(String(right), 'es', { numeric: true, sensitivity: 'base' });
  return Number(left) - Number(right);
}

function renderSummaryTable(rows) {
  const { key, direction } = state.summarySort;
  const ordered = [...rows].sort((a, b) => {
    const result = compareSummaryValues(a, b, key);
    return direction === 'asc' ? result : -result;
  });
  document.querySelectorAll('[data-summary-sort]').forEach(button => {
    const active = button.dataset.summarySort === key;
    button.textContent = `${button.textContent.replace(/ [↕▲▼]$/, '')} ${active ? (direction === 'asc' ? '▲' : '▼') : '↕'}`;
  });
  document.getElementById('summaryBody').innerHTML = ordered.map(r => {
    const g = r.growth_pct;
    const gCls = g === null ? '' : (g >= 0 ? 'growth-pos' : 'growth-neg');
    const gTxt = g === null ? 'sin base 2025' : `${g >= 0 ? '+' : ''}${g.toFixed(1)}%`;
    return `<tr>
      <td class="px-3 py-1.5 text-left">${r.label}</td>
      <td class="px-3 py-1.5 text-right font-mono text-gray-500">${fmtVal(state.metric, r.total_2025)}</td>
      <td class="px-3 py-1.5 text-right font-mono">${fmtVal(state.metric, r.total_2026)}</td>
      <td class="px-3 py-1.5 text-right font-mono">${['categoria', 'subcategoria', 'item', 'squad'].includes(state.level) ? fmtVal(state.metric, planTotal(r, PLAN_GROWTH.stretch)) : '—'}</td>
      <td class="px-3 py-1.5 text-right font-mono">${['categoria', 'subcategoria', 'item', 'squad'].includes(state.level) ? fmtVal(state.metric, planTotal(r, PLAN_GROWTH.business)) : '—'}</td>
      <td class="px-3 py-1.5 text-right ${gCls}">${gTxt}</td>
    </tr>`;
  }).join('') || '<tr><td class="px-3 py-2 text-gray-400" colspan="6">Selecciona al menos una entidad.</td></tr>';
}

function renderChartWithData(data, keys = [...state.selected], quantityData = {}, pesosData = {}) {
  const datasets = [];
  let i = 0;
  for (const key of keys) {
    const d = data[key];
    if (!d) continue;
    const color = PALETTE[i % PALETTE.length];
    datasets.push({ label: `${d.label} (2025)`, data: d.y2025, quantitySeries: quantityData[key]?.y2025, pesosSeries: pesosData[key]?.y2025, borderColor: color, backgroundColor: color, borderWidth: 1.5, borderDash: [2, 2], pointRadius: 0, tension: 0.2, yAxisID: 'y' });
    datasets.push({ label: `${d.label} (2026 YTD)`, data: d.y2026, quantitySeries: quantityData[key]?.y2026, pesosSeries: pesosData[key]?.y2026, lyReference: d.y2025, borderColor: color, backgroundColor: color, borderWidth: 3, pointRadius: 2, tension: 0.2, yAxisID: 'y' });
    datasets.push({ label: `${d.label} (% YoY mes)`, data: d.growth, borderColor: color, backgroundColor: color, borderWidth: 1, borderDash: [4, 3], pointRadius: 0, tension: 0.15, yAxisID: 'y1', hidden: true });
    if (['categoria', 'subcategoria', 'item', 'squad'].includes(state.level)) {
      const plans = [
        ['Stretch plan 2027 +50%', PLAN_GROWTH.stretch, '#ea1100'],
        ['Business plan 2027 +32.8%', PLAN_GROWTH.business, '#2a8703'],
      ];
      plans.forEach(([planLabel, growth, planColor]) => datasets.push({
        label: `${d.label} (${planLabel})`,
        data: buildPlanSeries(d, growth),
        lyReference: reference2026Series(d),
        borderColor: planColor,
        backgroundColor: planColor,
        borderWidth: 2,
        borderDash: [8, 4],
        pointRadius: 1,
        tension: 0.2,
        yAxisID: 'y',
      }));
      const flat = flatScenario(d, state.metric);
      datasets.push({
        label: `${d.label} (${flatScenarioLabel(flat)})`,
        scenarioKey: 'base',
        hidden: !state.scenarioVisibility.base,
        data: flat.data,
        lyReference: reference2026Series(d),
        borderColor: '#7a3ffe',
        backgroundColor: '#7a3ffe',
        borderWidth: 2,
        borderDash: [2, 5],
        pointRadius: 2,
        tension: 0.2,
        yAxisID: 'y',
      });
    }
    i++;
  }

  if (state.chart) state.chart.destroy();
  const ctx = document.getElementById('chart').getContext('2d');
  state.chart = new Chart(ctx, {
    type: 'line',
    data: { labels: MONTH_LABELS, datasets },
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      scales: {
        x: {},
        y: { position: 'left', ticks: { callback: v => fmtVal(state.metric, v) }, title: { display: true, text: state.metric === 'pesos' ? 'Pesos $' : 'Piezas' } },
        y1: { position: 'right', grid: { drawOnChartArea: false }, ticks: { callback: v => v.toFixed(0) + '%' }, title: { display: true, text: '% crec. YoY por mes (click leyenda para ver)' } },
      },
      plugins: {
        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } },
        tooltip: { callbacks: { label: tooltipLabel } },
      },
    },
  });

  renderSummaryTable(keys.map(k => data[k]).filter(Boolean));
}

async function onTeamChange(team) {
  state.team = team;
  state.selected = new Set();
  state.catFilter = '';
  state.subcatFilter = '';
  state.search = '';
  document.getElementById('catFilter').value = '';
  document.getElementById('subcatFilter').value = '';
  document.getElementById('search').value = '';
  await populateCatFilter();
  await buildPicker();
  renderCurrentView();
}

async function onLevelChange(level) {
  state.level = level;
  state.selected = new Set();
  state.catFilter = '';
  const squadLevel = level === 'squad' || level === 'total_negocio';
  document.getElementById('teamSelect').parentElement.style.display = squadLevel ? 'none' : '';
  if (squadLevel) {
    state.view = 'grafica';
    setActiveViewBtn();
    document.getElementById('chartWrap').style.display = 'block';
    document.getElementById('tableWrap').style.display = 'none';
  }
  state.subcatFilter = '';
  state.search = '';
  document.getElementById('catFilter').value = '';
  document.getElementById('subcatFilter').value = '';
  document.getElementById('search').value = '';
  setActiveLevelBtn();
  await buildPicker();
  await renderCurrentView();
}

function onViewChange(view) {
  state.view = view;
  setActiveViewBtn();
  const isChart = view === 'grafica' || view === 'squads';
  document.getElementById('chartWrap').style.display = isChart ? 'block' : 'none';
  document.getElementById('tableWrap').style.display = view === 'tabla' ? 'block' : 'none';
  document.getElementById('teamSelect').parentElement.style.display = view === 'squads' ? 'none' : '';
  document.getElementById('levelBtns').parentElement.style.display = view === 'squads' ? 'none' : '';
  document.getElementById('picker').parentElement.parentElement.style.display = view === 'squads' ? 'none' : '';
  renderCurrentView();
}

// ===== Tabla de Datos: precio/costo/margen/CR YoY/MoM/share .com-piso =====
function fmtPct(v) {
  if (v === null || v === undefined) return '<span class="text-gray-300">s/d</span>';
  const cls = v >= 0 ? 'growth-pos' : 'growth-neg';
  return `<span class="${cls}">${v >= 0 ? '+' : ''}${v.toFixed(1)}%</span>`;
}
function fmtMoneyOrDash(v) {
  return (v === null || v === undefined) ? '<span class="text-gray-300">s/d</span>' : fmtMoney(v);
}

function populateTableEntitySelect(entityLabels) {
  const sel = document.getElementById('tableEntitySelect');
  const keys = [...state.selected];
  if (!keys.length) { sel.innerHTML = '<option value="">Selecciona al menos una entidad</option>'; return; }
  if (!state.tableEntity || !keys.includes(state.tableEntity)) state.tableEntity = keys[0];
  sel.innerHTML = keys.map(k => `<option value="${k}" ${k === state.tableEntity ? 'selected' : ''}>${(entityLabels && entityLabels[k]) || k}</option>`).join('');
}

async function renderMetricsTable() {
  const keys = [...state.selected];
  const tbody = document.getElementById('metricsTableBody');
  if (!keys.length) {
    populateTableEntitySelect({});
    tbody.innerHTML = '<tr><td class="px-2 py-2 text-gray-400" colspan="20">Selecciona al menos una entidad.</td></tr>';
    state.currentTableEntity = null;
    hideElasticity();
    return;
  }
  const data = await api('/api/metrics_table', { team: state.team, level: state.level, keys: keys.join(',') });
  const labels = {};
  Object.entries(data).forEach(([k, v]) => { labels[k] = v.label; });
  populateTableEntitySelect(labels);

  const entity = data[state.tableEntity];
  if (!entity) {
    tbody.innerHTML = '<tr><td class="px-2 py-2 text-gray-400" colspan="20">Sin datos para esta entidad.</td></tr>';
    state.currentTableEntity = null;
    hideElasticity();
    return;
  }
  state.currentTableEntity = entity;

  tbody.innerHTML = entity.rows.map(r => `
    <tr class="border-t">
      <td class="px-2 py-1 font-medium">${r.mes_label}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${fmtMoney(r.pesos_ly)}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoneyOrDash(r.pesos_ty)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${Math.round(r.pzas_ly).toLocaleString('es-MX')}</td>
      <td class="px-2 py-1 text-right font-mono">${r.pzas_ty === null ? '<span class="text-gray-300">s/d</span>' : Math.round(r.pzas_ty).toLocaleString('es-MX')}</td>
      <td class="px-2 py-1 text-right">${fmtPct(r.cr_yoy)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(r.mom_ty !== null && r.mom_ty !== undefined ? r.mom_ty : r.mom_ly)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${fmtMoneyOrDash(r.utilidad_ly)}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoneyOrDash(r.utilidad_ty)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(r.margen_pct_ly)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(r.margen_pct_ty)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(r.margen_inicial_pct_ly)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(r.margen_inicial_pct_ty)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(r.margen_sostenido_pct_ly)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(r.margen_sostenido_pct_ty)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${fmtMoneyOrDash(r.precio_prom_ly)}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoneyOrDash(r.precio_prom_ty)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${fmtMoneyOrDash(r.costo_prom_ly)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-400">${fmtMoneyOrDash(r.costo_prom_ty)}</td>
      <td class="px-2 py-1 text-right">${r.share_com_ty === null ? '<span class="text-gray-300">s/d</span>' : r.share_com_ty.toFixed(0) + '%'}</td>
    </tr>`).join('') + `
    <tr class="border-t-2 font-semibold bg-gray-50">
      <td class="px-2 py-1">YTD 2026</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${fmtMoney(entity.total_2025.pesos)} (Total LY)</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoney(entity.ytd_2026.pesos)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${Math.round(entity.total_2025.pzas).toLocaleString('es-MX')}</td>
      <td class="px-2 py-1 text-right font-mono">${Math.round(entity.ytd_2026.pzas).toLocaleString('es-MX')}</td>
      <td class="px-2 py-1 text-right">${fmtPct(entity.ytd_2026.cr_yoy)}</td>
      <td class="px-2 py-1 text-right">-</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoneyOrDash(entity.total_2025.utilidad)}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoneyOrDash(entity.ytd_2026.utilidad)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(entity.total_2025.margen_pct)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(entity.ytd_2026.margen_pct)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(entity.total_2025.margen_inicial_pct)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(entity.ytd_2026.margen_inicial_pct)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(entity.total_2025.margen_sostenido_pct)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(entity.ytd_2026.margen_sostenido_pct)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${fmtMoneyOrDash(entity.total_2025.precio_prom)}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoneyOrDash(entity.ytd_2026.precio_prom)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-500">${fmtMoneyOrDash(entity.total_2025.costo_prom)}</td>
      <td class="px-2 py-1 text-right font-mono text-gray-400">${fmtMoneyOrDash(entity.ytd_2026.costo_prom)}</td>
      <td class="px-2 py-1 text-right">${entity.ytd_2026.share_com === null ? '-' : entity.ytd_2026.share_com.toFixed(0) + '%'}</td>
    </tr>`;

  seedElasticityFromEntity(entity);
}

// ===== Simulador de Elasticidad Precio - Margen - Volumen =====
// 100% client-side (no vuelve a pegarle a BigQuery/parquet) -- toma como
// semilla Precio/Costo Promedio YTD 2026 de la entidad ya cargada en la
// Tabla de Datos, pero Piezas Actuales usa el PROMEDIO MENSUAL de ese
// YTD (ver seedElasticityFromEntity, cambio 08-sep-2026 a peticion de
// Alberto) -- asi el simulador siempre razona sobre "un mes tipico", sin
// importar que tan avanzado vaya el año.
//
// REDISEÑO 07-sep-2026 (pedido explicito de Alberto: "piezas y
// elasticidad no deben ser parametrizables"): antes Piezas Actuales y
// Elasticidad eran inputs libres que el usuario podia escribir a mano
// (riesgo de numeros inconsistentes con la venta real). Ahora:
//   - Piezas Actuales es un dato REAL fijo (viene de la entidad, campo
//     de solo lectura -- ya no se puede escribir).
//   - Elasticidad ya NO es un coeficiente editable -- se fija a
//     UNITARIA (-1): 1% de cambio de precio = 1% de cambio de piezas
//     en sentido contrario. Matematicamente esto equivale a mantener
//     la Venta $ actual CONSTANTE entre "Actual" y "Escenario", asi
//     que las piezas del escenario se calculan DIRECTO como el
//     equivalente en piezas para llegar a esa misma venta $ al nuevo
//     precio (Piezas Escenario = Venta $ Actual / Nuevo Precio) -- sin
//     necesidad de un coeficiente de elasticidad separado.
const elState = { syncing: false };

function hideElasticity() {
  document.getElementById('elasticityWrap').style.display = 'none';
  document.getElementById('recoveryPanel').style.display = 'none';
  hideForecast();
  const utilityWrap = document.getElementById('utility2027Wrap');
  if (utilityWrap) utilityWrap.style.display = 'none';
}

function showElasticity() {
  document.getElementById('elasticityWrap').style.display = 'block';
}

function seedElasticityFromEntity(entity) {
  if (!entity) {
    hideElasticity();
    return;
  }
  showElasticity();
  showForecast();
  const warn = document.getElementById('elasticityWarning');
  const sinDatos = entity.ytd_2026.precio_prom === null || entity.ytd_2026.costo_prom === null;
  if (sinDatos) {
    warn.style.display = 'block';
    warn.textContent = 'Esta entidad no tiene precio/costo promedio YTD 2026 calculable (ej. sin venta en el periodo) -- ingresa los valores manualmente abajo para poder simular.';
  } else {
    warn.style.display = 'none';
    warn.textContent = '';
  }
  // Piezas Actuales -- pedido explicito de Alberto 08-sep-2026: usar el
  // PROMEDIO MENSUAL (YTD 2026 piezas / meses transcurridos), NO el
  // acumulado YTD crudo. Con el acumulado, un simulador corrido en
  // septiembre (8 meses acumulados) infla Venta $/Costo $/Utilidad del
  // escenario "Actual" ~8x vs. lo que de verdad pasa en UN mes -- lo que
  // a su vez exagera el impacto (y la Utilidad a recuperar) de cualquier
  // cambio de precio. Precio/Costo Promedio NO se tocan aqui porque ya
  // son tasas por unidad (no se acumulan con los meses).
  const nMo = state.nMonths2026 || 1;
  const pzasPromedioMensual = (entity.ytd_2026.pzas ?? 0) / nMo;

  document.getElementById('elPrecioActual').value = entity.ytd_2026.precio_prom ?? 0;
  document.getElementById('elCostoActual').value = entity.ytd_2026.costo_prom ?? 0;
  document.getElementById('elPzasActual').value = Math.round(pzasPromedioMensual);
  document.getElementById('elNuevoPrecio').value = entity.ytd_2026.precio_prom ?? 0;
  document.getElementById('elPctCambioPrecio').value = 0;
  computeElasticity();
}

function syncFromNuevoPrecio() {
  if (elState.syncing) return;
  elState.syncing = true;
  const precioActual = parseFloat(document.getElementById('elPrecioActual').value) || 0;
  const nuevoPrecio = parseFloat(document.getElementById('elNuevoPrecio').value);
  if (precioActual && !isNaN(nuevoPrecio)) {
    document.getElementById('elPctCambioPrecio').value = (((nuevoPrecio - precioActual) / precioActual) * 100).toFixed(2);
  }
  elState.syncing = false;
  computeElasticity();
}

function syncFromPctCambio() {
  if (elState.syncing) return;
  elState.syncing = true;
  const precioActual = parseFloat(document.getElementById('elPrecioActual').value) || 0;
  const pct = parseFloat(document.getElementById('elPctCambioPrecio').value);
  if (precioActual && !isNaN(pct)) {
    document.getElementById('elNuevoPrecio').value = (precioActual * (1 + pct / 100)).toFixed(2);
  }
  elState.syncing = false;
  computeElasticity();
}

function computeElasticity() {
  const precioActual = parseFloat(document.getElementById('elPrecioActual').value) || 0;
  const costoActual = parseFloat(document.getElementById('elCostoActual').value) || 0;
  const pzasActual = parseFloat(document.getElementById('elPzasActual').value) || 0;
  let nuevoPrecio = parseFloat(document.getElementById('elNuevoPrecio').value);
  if (isNaN(nuevoPrecio)) nuevoPrecio = precioActual;

  const pctCambioPrecio = precioActual ? ((nuevoPrecio - precioActual) / precioActual) * 100 : 0;

  // Elasticidad unitaria fija: Piezas Escenario = Venta $ Actual / Nuevo
  // Precio -- el equivalente en piezas para llegar a la MISMA venta $ que
  // ya se tenia, al nuevo precio. Esto es matematicamente el mismo
  // resultado que "%cambio_piezas = -1 x %cambio_precio" pero mas directo
  // y sin arrastrar error de redondeo del %.
  const ventaActual = precioActual * pzasActual;
  const pzasEscenario = nuevoPrecio ? ventaActual / nuevoPrecio : pzasActual;
  const pctCambioPzas = pzasActual ? ((pzasEscenario - pzasActual) / pzasActual) * 100 : 0;

  const margenActualUnit = precioActual - costoActual;
  const margenActualPct = precioActual ? (margenActualUnit / precioActual) * 100 : null;
  const margenNuevoUnit = nuevoPrecio - costoActual;
  const margenNuevoPct = nuevoPrecio ? (margenNuevoUnit / nuevoPrecio) * 100 : null;

  const escenarios = [
    {
      label: 'Actual (prom. mensual)', precio: precioActual, margenPct: margenActualPct, margenUnit: margenActualUnit,
      pzas: pzasActual, venta: precioActual * pzasActual, costoTotal: costoActual * pzasActual,
      utilidad: margenActualUnit * pzasActual,
    },
    {
      label: 'Escenario', precio: nuevoPrecio, margenPct: margenNuevoPct, margenUnit: margenNuevoUnit,
      pzas: pzasEscenario, venta: nuevoPrecio * pzasEscenario, costoTotal: costoActual * pzasEscenario,
      utilidad: margenNuevoUnit * pzasEscenario,
    },
  ];

  renderElasticityTable(escenarios, pctCambioPrecio, pctCambioPzas);
  renderRecoveryPanel(pctCambioPrecio, escenarios[0], margenNuevoUnit, pzasEscenario);
  renderForecastChart();
  renderUtility2027Chart();
}

function renderElasticityTable(escenarios, pctCambioPrecio, pctCambioPzas) {
  const tbody = document.getElementById('elasticityTableBody');
  tbody.innerHTML = escenarios.map((e, i) => `
    <tr class="border-t ${i === 1 ? 'font-semibold bg-gray-50' : ''}">
      <td class="px-2 py-1">${e.label}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoney(e.precio)}</td>
      <td class="px-2 py-1 text-right">${fmtPct(e.margenPct)}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoney(e.margenUnit)}</td>
      <td class="px-2 py-1 text-right font-mono">${Math.round(e.pzas).toLocaleString('es-MX')}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoney(e.venta)}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoney(e.costoTotal)}</td>
      <td class="px-2 py-1 text-right font-mono">${fmtMoney(e.utilidad)}</td>
    </tr>`).join('');

  const actual = escenarios[0];
  const escenario = escenarios[1];
  const deltaVenta = escenario.venta - actual.venta;
  const deltaPzas = escenario.pzas - actual.pzas;
  const deltaUtilidad = escenario.utilidad - actual.utilidad;
  const deltaMargenPct = (escenario.margenPct ?? 0) - (actual.margenPct ?? 0);

  const summary = document.getElementById('elasticitySummary');
  const dirPrecio = pctCambioPrecio >= 0 ? 'sube' : 'baja';
  const dirPzas = pctCambioPzas >= 0 ? 'suben' : 'bajan';
  summary.innerHTML = `
    Si el precio <b>${dirPrecio} ${Math.abs(pctCambioPrecio).toFixed(1)}%</b>, con elasticidad unitaria fija
    (1% precio = 1% piezas en sentido contrario), las piezas esperadas <b>${dirPzas} ${Math.abs(pctCambioPzas).toFixed(1)}%</b>
    (de ${Math.round(actual.pzas).toLocaleString('es-MX')} a ${Math.round(escenario.pzas).toLocaleString('es-MX')} piezas) --
    la Venta $ se mantiene ~constante a proposito (esa es la definicion de elasticidad unitaria).<br>
    Margen % pasa de ${actual.margenPct === null ? 's/d' : actual.margenPct.toFixed(1) + '%'} a
    ${escenario.margenPct === null ? 's/d' : escenario.margenPct.toFixed(1) + '%'}
    (${deltaMargenPct >= 0 ? '+' : ''}${deltaMargenPct.toFixed(1)} pts).<br>
    Venta $ ${deltaVenta >= 0 ? '+' : ''}${fmtMoney(deltaVenta)} vs actual, Piezas ${deltaPzas >= 0 ? '+' : ''}${Math.round(deltaPzas).toLocaleString('es-MX')} vs actual,
    Utilidad $ <b class="${deltaUtilidad >= 0 ? 'growth-pos' : 'growth-neg'}">${deltaUtilidad >= 0 ? '+' : ''}${fmtMoney(deltaUtilidad)}</b> vs actual.
  `;
}

// ===== Recuperacion de Utilidad ante un descuento (pedido explicito de
// Alberto 07-sep-2026): "cuantas piezas mas tendriamos que vender para
// recuperar la utilidad en caso de buscar un % de descuento negativo".
//
// Por que hace falta esto ADEMAS del Escenario de elasticidad: bajo
// elasticidad unitaria la Venta $ se mantiene ~constante entre Actual y
// Escenario (por diseno, ver arriba) -- pero la UTILIDAD NO, porque el
// descuento baja el Margen $/pza aunque las piezas suban. Este panel
// calcula el volumen EXTRA (mas alla de lo que la elasticidad ya
// predice) necesario para que la Utilidad vuelva a ser la misma que
// hoy, dado el margen unitario mas chico del precio con descuento.
//
// Formula: Piezas Necesarias = Utilidad Actual / Margen $ Unitario Nuevo
// (division exacta -- si el margen nuevo es <= 0, NINGUN volumen
// alcanza para recuperar la utilidad, se avisa explicito en vez de dar
// un numero sin sentido como infinito o negativo).
function renderRecoveryPanel(pctCambioPrecio, actual, margenNuevoUnit, pzasEscenario) {
  const panel = document.getElementById('recoveryPanel');
  // Solo aplica a descuentos (precio mas bajo que el actual) -- pedido
  // explicito: "en caso de buscar un % de descuento negativo". Con precio
  // igual o mayor no hay nada que "recuperar" (el margen no se erosiona).
  if (pctCambioPrecio >= 0) {
    panel.style.display = 'none';
    return;
  }

  const utilidadActual = actual.utilidad;

  if (margenNuevoUnit <= 0) {
    panel.style.display = 'block';
    panel.className = 'text-xs mt-3 p-3 rounded-lg border border-red-300 bg-red-50 text-red-700';
    panel.innerHTML = `
      <b>Imposible recuperar la Utilidad con este descuento.</b> Al Nuevo Precio propuesto, el Margen $/pza
      es ${fmtMoney(margenNuevoUnit)} (cero o negativo) -- estarias vendiendo a costo o perdiendo dinero por
      pieza, así que NINGUN volumen de venta compensa la Utilidad. Hay que subir el precio, bajar el costo,
      o aceptar el descuento como estrategia de volumen/trafico (no de utilidad).`;
    return;
  }

  const pzasParaRecuperar = utilidadActual / margenNuevoUnit;
  const piezasAdicionalesVsActual = pzasParaRecuperar - actual.pzas;
  const piezasAdicionalesVsEscenario = pzasParaRecuperar - pzasEscenario;
  const pctAdicionalVsActual = actual.pzas ? (piezasAdicionalesVsActual / actual.pzas) * 100 : null;

  panel.style.display = 'block';
  panel.className = 'text-xs mt-3 p-3 rounded-lg border border-blue-200 bg-blue-50 text-blue-900';
  panel.innerHTML = `
    <b>Recuperar la Utilidad actual con este descuento (${Math.abs(pctCambioPrecio).toFixed(1)}% mas barato):</b><br>
    Necesitarias vender <b>${Math.round(pzasParaRecuperar).toLocaleString('es-MX')} piezas</b> en total
    (vs. ${Math.round(actual.pzas).toLocaleString('es-MX')} piezas hoy) para igualar la Utilidad actual de
    ${fmtMoney(utilidadActual)} -- eso es
    <b>${piezasAdicionalesVsActual >= 0 ? '+' : ''}${Math.round(piezasAdicionalesVsActual).toLocaleString('es-MX')} piezas
    (${pctAdicionalVsActual === null ? 's/d' : (pctAdicionalVsActual >= 0 ? '+' : '') + pctAdicionalVsActual.toFixed(1) + '%'}) vs. hoy</b>.<br>
    La elasticidad unitaria por si sola (arriba) solo llega a ${Math.round(pzasEscenario).toLocaleString('es-MX')}
    piezas -- <b>faltarian ${Math.round(piezasAdicionalesVsEscenario).toLocaleString('es-MX')} piezas MAS</b> de lo que
    la demanda esperada por el propio descuento ya trae, para de verdad recuperar la Utilidad (no solo la Venta $).
  `;
}

// ===== Proyeccion Resto del Ano 2026 (con nuevo precio propuesto) =====
// Pedido explicito de Alberto 07-sep-2026: "grafica que estime los meses
// restantes del año de acuerdo a tendencia LY y/o TY con el nuevo precio
// propuesto". 100% client-side, reusa entity.rows (ya trae LY y TY mes a
// mes) mas los campos del simulador de elasticidad de arriba -- no
// dispara ninguna llamada nueva a la API.
//
// Metodologia: 1) calcula el ratio de crecimiento YoY en piezas
// observado en los meses YA transcurridos de 2026 (TY/LY de esos meses)
// -- esa es la "tendencia TY". 2) aplica ese ratio a los meses LY que
// FALTAN del año para proyectar un escenario "sin cambio de precio".
// 3) aplica el factor de elasticidad unitaria (mismo que el simulador de
// arriba: Piezas Escenario / Piezas Actual) para proyectar el escenario
// "con el Nuevo Precio Propuesto".
function hideForecast() {
  const wrap = document.getElementById('forecastWrap');
  if (wrap) wrap.style.display = 'none';
}

function showForecast() {
  const wrap = document.getElementById('forecastWrap');
  if (wrap) wrap.style.display = 'block';
}

function median(values) {
  const ordered = [...values].sort((a, b) => a - b);
  if (!ordered.length) return null;
  const middle = Math.floor(ordered.length / 2);
  return ordered.length % 2 ? ordered[middle] : (ordered[middle - 1] + ordered[middle]) / 2;
}

function computeObservedElasticity(rows) {
  const observations = [];
  rows.forEach(row => {
    const priceLy = row.precio_prom_ly;
    const priceTy = row.precio_prom_ty;
    const pzasLy = row.pzas_ly;
    const pzasTy = row.pzas_ty;
    if (!priceLy || !priceTy || !pzasLy || !pzasTy) return;
    const priceDelta = (priceTy - priceLy) / priceLy;
    const demandDelta = (pzasTy - pzasLy) / pzasLy;
    // Sólo usamos meses donde bajar precio vino acompañado de más demanda.
    if (priceDelta < 0 && demandDelta > 0) observations.push(demandDelta / priceDelta);
  });
  const observed = median(observations);
  return { value: observed !== null ? observed : FLAT_SCENARIO_ELASTICITY, sample: observations.length };
}

function computeUtility2027() {
  const entity = state.currentTableEntity;
  if (!entity?.rows?.length) return null;
  const rows = entity.rows;
  let ly = 0;
  let ty = 0;
  rows.forEach(row => {
    if (row.pzas_ty !== null && row.pzas_ty !== undefined) {
      ty += row.pzas_ty || 0;
      ly += row.pzas_ly || 0;
    }
  });
  const trendFactor = ly ? ty / ly : 1;
  const precio = parseFloat(document.getElementById('elPrecioActual')?.value) || 0;
  const costo = parseFloat(document.getElementById('elCostoActual')?.value) || 0;
  if (!precio || !costo) return null;

  const precio2027 = precio * (1 + FLAT_SCENARIO_INFLATION / 100);
  const demandFactorInflacion = Math.pow(1 + FLAT_SCENARIO_INFLATION / 100, FLAT_SCENARIO_ELASTICITY);
  const costoRecomendado = costo * (1 - RECOMMENDED_COST_IMPROVEMENT / 100);
  const elasticity = computeObservedElasticity(rows);
  // Se reinvierte 50% del ahorro unitario en precio para buscar volumen;
  // el otro 50% queda como mejora de utilidad. Es un supuesto prudente y visible.
  const passThrough = 0.5;
  const priceReductionFromCost = (costo - costoRecomendado) * passThrough;
  const directPriceDiscount = precio2027 * (DIRECT_PRICE_DISCOUNT / 100);
  const priceReduction = priceReductionFromCost + directPriceDiscount;
  const precioRecomendado = Math.max(precio2027 - priceReduction, 0);
  const demandFactorLeverage = precio2027 ? Math.pow(precioRecomendado / precio2027, elasticity.value) : 1;
  const base = [];
  const recomendado = [];
  const basePzasSeries = [];
  const recommendedPzasSeries = [];
  const baseSalesSeries = [];
  const recommendedSalesSeries = [];
  const providerFundingSeries = [];
  let basePzasTotal = 0;
  let recommendedPzasTotal = 0;
  let baseSalesTotal = 0;
  let recommendedSalesTotal = 0;
  let providerFundingTotal = 0;
  rows.forEach(row => {
    const referencia = row.pzas_ty ?? row.pzas_ly ?? 0;
    const basePzas = referencia * trendFactor * demandFactorInflacion;
    const recommendedPzas = basePzas * demandFactorLeverage;
    basePzasSeries.push(basePzas);
    recommendedPzasSeries.push(recommendedPzas);
    baseSalesSeries.push(basePzas * precio2027);
    const providerFunding = recommendedPzas * (precio2027 - precioRecomendado);
    recommendedSalesSeries.push(recommendedPzas * precioRecomendado);
    providerFundingSeries.push(providerFunding);
    base.push(basePzas * (precio2027 - costo));
    // El proveedor cubre el descuento: la utilidad del negocio se calcula
    // con el precio base 2027, no con el precio rebajado al consumidor.
    recomendado.push(recommendedPzas * (precio2027 - costoRecomendado));
    basePzasTotal += basePzas;
    recommendedPzasTotal += recommendedPzas;
    baseSalesTotal += basePzas * precio2027;
    recommendedSalesTotal += recommendedPzas * precioRecomendado;
    providerFundingTotal += providerFunding;
  });
  return {
    labels: rows.map(row => row.mes_label), base, recomendado, basePzas: basePzasSeries, recommendedPzas: recommendedPzasSeries, baseSales: baseSalesSeries, recommendedSales: recommendedSalesSeries, trendFactor,
    elasticity: elasticity.value, elasticitySample: elasticity.sample,
    basePzasTotal, recommendedPzasTotal, baseSalesTotal, recommendedSalesTotal,
    providerFundingSeries, providerFundingTotal,
    supportedSalesTotal: recommendedSalesTotal + providerFundingTotal,
    priceReduction, priceReductionFromCost, directPriceDiscount, passThrough,
    precio2027, precioRecomendado, demandFactorLeverage,
  };
}

function renderUtility2027Chart() {
  const wrap = document.getElementById('utility2027Wrap');
  if (!wrap) return;
  const data = computeUtility2027();
  if (!data) { wrap.style.display = 'none'; return; }
  wrap.style.display = 'block';
  const metric = ['pzas', 'pesos', 'utilidad'].includes(state.utility2027Metric) ? state.utility2027Metric : 'utilidad';
  const series = metric === 'pzas'
    ? { base: data.basePzas, recomendado: data.recommendedPzas }
    : metric === 'pesos'
      ? { base: data.baseSales, recomendado: data.recommendedSales }
      : { base: data.base, recomendado: data.recomendado };
  const fmtMetric = metric === 'pzas' ? value => Math.round(value).toLocaleString('es-MX') : fmtMoney;
  const metricLabel = { pzas: 'Piezas', pesos: 'Venta $', utilidad: 'Utilidad $' }[metric];
  if (state.utility2027Chart) state.utility2027Chart.destroy();
  state.utility2027Chart = new Chart(document.getElementById('utility2027Chart').getContext('2d'), {
    type: 'line',
    data: { labels: data.labels, datasets: [
      { label: `2027 base: ${metricLabel}, sin mejora de costo`, scenarioKey: 'base', hidden: !state.scenarioVisibility.base, data: series.base, borderColor: PALETTE[0], backgroundColor: PALETTE[0], borderWidth: 2, pointRadius: 2, tension: 0.2 },
      { label: `2027 recomendado: ${metricLabel}, elasticidad + costo -${RECOMMENDED_COST_IMPROVEMENT}% + descuento directo -${DIRECT_PRICE_DISCOUNT}%`, scenarioKey: 'recommended', hidden: !state.scenarioVisibility.recommended, data: series.recomendado, borderColor: '#7a3ffe', backgroundColor: '#7a3ffe', borderWidth: 3, pointRadius: 3, tension: 0.2 },
    ]},
    options: { responsive: true, maintainAspectRatio: false, interaction: { mode: 'index', intersect: false },
      scales: { y: { ticks: { callback: value => fmtMetric(value) }, title: { display: true, text: metricLabel } } },
      plugins: { legend: { position: 'bottom' }, tooltip: { callbacks: { label: context => `${context.dataset.label}: ${fmtMetric(context.parsed.y)}` } } } },
  });
  const baseTotal = data.base.reduce((sum, value) => sum + value, 0);
  const recommendedTotal = data.recomendado.reduce((sum, value) => sum + value, 0);
  const deltaPzas = data.recommendedPzasTotal - data.basePzasTotal;
  const deltaSales = data.recommendedSalesTotal - data.baseSalesTotal;
  const supportedDeltaSales = data.supportedSalesTotal - data.baseSalesTotal;
  const activeView = state.scenarioVisibility.recommended
    ? 'Base + recomendación apalancada'
    : 'Sólo escenario base (recomendación oculta)';
  const recommendationLine = state.scenarioVisibility.recommended
    ? `Utilidad recomendada con apoyo proveedor: <b>${fmtMoney(recommendedTotal)}</b>. Incremental de utilidad: <b class="growth-pos">+${fmtMoney(recommendedTotal - baseTotal)}</b>.<br>Piezas incrementales: <b class="growth-pos">+${Math.round(deltaPzas).toLocaleString('es-MX')}</b>. Venta incremental al consumidor: <b class="growth-pos">+${fmtMoney(deltaSales)}</b>.<br>Aportación proveedor: <b>${fmtMoney(data.providerFundingTotal)}</b>. Venta reconocida con apoyo: <b class="growth-pos">+${fmtMoney(supportedDeltaSales)}</b> vs. base.`
    : '<span class="text-gray-500">La recomendación está oculta; activa el control para mostrar su línea e incrementales.</span>';
  document.getElementById('utility2027Summary').innerHTML = `
    <b>Vista activa: ${activeView}</b><br>
    Tendencia aplicada: <b>${(data.trendFactor * 100 - 100).toFixed(1)}%</b> vs. LY comparable.
    Elasticidad observada: <b>${data.elasticity.toFixed(2)}</b> (${data.elasticitySample} meses con precio abajo y demanda arriba); ${data.elasticitySample ? 'se usa la mediana observada' : 'sin muestra suficiente, se usa fallback -1'}.
    Se reinvierte <b>${(data.passThrough * 100).toFixed(0)}%</b> del ahorro de costo: <b>${fmtMoney(data.priceReductionFromCost)}</b> por unidad,
    más descuento directo adicional de <b>${DIRECT_PRICE_DISCOUNT}%</b> (<b>${fmtMoney(data.directPriceDiscount)}</b> por unidad).
    Reducción total de precio: <b>${fmtMoney(data.priceReduction)}</b> por unidad.<br>
    Utilidad base 2027: <b>${fmtMoney(baseTotal)}</b>.<br>${recommendationLine}
  `;
}

function computeForecastSeries() {
  const entity = state.currentTableEntity;
  const nMo = state.nMonths2026;
  if (!entity || nMo >= 12) return null;
  const rows = entity.rows;

  // Tendencia TY: ratio de piezas TY/LY en los meses ya transcurridos.
  let sumPzasLyYtd = 0, sumPzasTyYtd = 0;
  for (let i = 0; i < nMo; i++) {
    sumPzasLyYtd += rows[i].pzas_ly || 0;
    sumPzasTyYtd += rows[i].pzas_ty || 0;
  }
  const growthPzas = sumPzasLyYtd ? (sumPzasTyYtd / sumPzasLyYtd) : 1;

  // Factor de elasticidad unitaria del simulador de arriba (mismo calculo
  // que computeElasticity() -- se re-lee de los inputs para no duplicar
  // estado en dos lugares distintos, DRY).
  const precioActual = parseFloat(document.getElementById('elPrecioActual').value) || 0;
  const costoActual = parseFloat(document.getElementById('elCostoActual').value) || 0;
  const pzasActualSim = parseFloat(document.getElementById('elPzasActual').value) || 0;
  let nuevoPrecio = parseFloat(document.getElementById('elNuevoPrecio').value);
  if (isNaN(nuevoPrecio)) nuevoPrecio = precioActual;
  const ventaActualSim = precioActual * pzasActualSim;
  const pzasEscenarioSim = nuevoPrecio ? ventaActualSim / nuevoPrecio : pzasActualSim;
  const factorPrecio = pzasActualSim ? (pzasEscenarioSim / pzasActualSim) : 1;

  const labels = [];
  const pzas = { ly: [], sinCambio: [], conCambio: [] };
  const pesos = { ly: [], sinCambio: [], conCambio: [] };
  const utilidad = { ly: [], sinCambio: [], conCambio: [] };

  for (let m = nMo + 1; m <= 12; m++) {
    const r = rows[m - 1];
    labels.push(r.mes_label);
    const pzasLy = r.pzas_ly || 0;
    const pzasSinCambio = pzasLy * growthPzas;
    const pzasConCambio = pzasSinCambio * factorPrecio;

    pzas.ly.push(pzasLy);
    pzas.sinCambio.push(pzasSinCambio);
    pzas.conCambio.push(pzasConCambio);

    pesos.ly.push(r.pesos_ly || 0);
    pesos.sinCambio.push(pzasSinCambio * precioActual);
    pesos.conCambio.push(pzasConCambio * nuevoPrecio);

    utilidad.ly.push(r.utilidad_ly);
    utilidad.sinCambio.push(pzasSinCambio * (precioActual - costoActual));
    utilidad.conCambio.push(pzasConCambio * (nuevoPrecio - costoActual));
  }

  return { labels, pzas, pesos, utilidad, growthPzas, factorPrecio };
}

function renderForecastChart() {
  const emptyMsg = document.getElementById('forecastEmpty');
  const chartBox = document.getElementById('forecastChartBox');
  if (!emptyMsg || !chartBox) return;  // forecastWrap oculto (hideForecast ya se llamo)

  const data = computeForecastSeries();
  if (!data) {
    emptyMsg.style.display = 'block';
    chartBox.style.display = 'none';
    return;
  }
  emptyMsg.style.display = 'none';
  chartBox.style.display = 'block';

  const metric = ['pzas', 'pesos', 'utilidad'].includes(state.forecastMetric) ? state.forecastMetric : 'utilidad';
  const series = data[metric];
  if (!series) return;  // defensivo -- nunca deberia pasar, pero evita un crash silencioso
  const fmt = metric === 'pzas' ? (v => Math.round(v).toLocaleString('es-MX')) : fmtMoney;
  const metricLabel = { pzas: 'Piezas', pesos: 'Venta $', utilidad: 'Utilidad $' }[metric];

  if (state.forecastChart) state.forecastChart.destroy();
  const ctx = document.getElementById('forecastChart').getContext('2d');
  state.forecastChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [
        { label: 'LY (real)', data: series.ly, borderColor: '#9ca3af', backgroundColor: '#9ca3af', borderDash: [3, 3], borderWidth: 1.5, pointRadius: 2, tension: 0.2 },
        { label: 'Sin recomendación: precio +4%, sin mejora de costo', scenarioKey: 'base', hidden: !state.scenarioVisibility.base, data: series.sinCambio, borderColor: PALETTE[0], backgroundColor: PALETTE[0], borderWidth: 2, pointRadius: 2, tension: 0.2 },
        { label: 'Sin recomendación: precio/elasticidad', scenarioKey: 'base', hidden: !state.scenarioVisibility.base, data: series.conCambio, borderColor: PALETTE[1], backgroundColor: PALETTE[1], borderWidth: 2, pointRadius: 2, borderDash: [6, 3], tension: 0.2 },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      scales: { y: { ticks: { callback: v => fmt(v) }, title: { display: true, text: metricLabel } } },
      plugins: {
        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } },
        tooltip: { callbacks: { label: c => `${c.dataset.label}: ${c.parsed.y === null ? 's/d' : fmt(c.parsed.y)}` } },
      },
    },
  });

  const sum = arr => arr.reduce((a, b) => a + (b || 0), 0);
  const totalLy = sum(series.ly);
  const totalSinCambio = sum(series.sinCambio);
  const totalConCambio = sum(series.conCambio);
  const deltaVsSinCambio = totalConCambio - totalSinCambio;
  document.getElementById('forecastSummary').innerHTML = `
    Resto del año (${data.labels.join(', ')}) -- ${metricLabel}: LY real <b>${fmt(totalLy)}</b>,
    escenario 2026 sin mejora de costo <b>${fmt(totalConCambio)}</b>
    (<span class="${deltaVsSinCambio >= 0 ? 'growth-pos' : 'growth-neg'}">${deltaVsSinCambio >= 0 ? '+' : ''}${fmt(deltaVsSinCambio)}</span> vs. tendencia sin cambio de precio).
  `;
}

/** El forecast se dibuja como grafica (no hay <table> en el DOM), asi
 * que arma el CSV directo desde computeForecastSeries() con las 3
 * metricas juntas (piezas/venta/utilidad) para no perder informacion
 * solo por el filtro visual del selector de metrica. */
function downloadForecastCsv() {
  const data = computeForecastSeries();
  if (!data) {
    alert('No hay proyeccion disponible todavia -- selecciona una entidad con meses restantes en el año.');
    return;
  }
  const header = 'Mes,Piezas LY,Piezas Proy. Sin Cambio,Piezas Proy. Con Nuevo Precio,Venta $ LY,Venta $ Proy. Sin Cambio,Venta $ Proy. Con Nuevo Precio,Utilidad $ LY,Utilidad $ Proy. Sin Cambio,Utilidad $ Proy. Con Nuevo Precio';
  const rows = data.labels.map((label, i) => [
    label,
    Math.round(data.pzas.ly[i]), Math.round(data.pzas.sinCambio[i]), Math.round(data.pzas.conCambio[i]),
    Math.round(data.pesos.ly[i]), Math.round(data.pesos.sinCambio[i]), Math.round(data.pesos.conCambio[i]),
    data.utilidad.ly[i] === null ? '' : Math.round(data.utilidad.ly[i]),
    Math.round(data.utilidad.sinCambio[i]), Math.round(data.utilidad.conCambio[i]),
  ].join(','));
  triggerCsvDownload([header, ...rows].join('\r\n'), 'proyeccion_resto_ano');
}

document.getElementById('teamSelect').addEventListener('change', e => onTeamChange(e.target.value));
document.querySelectorAll('#levelBtns .btn').forEach(btn => btn.addEventListener('click', () => onLevelChange(btn.dataset.level)));
document.querySelectorAll('#viewBtns .btn').forEach(btn => btn.addEventListener('click', () => onViewChange(btn.dataset.view)));
document.getElementById('tableEntitySelect').addEventListener('change', e => { state.tableEntity = e.target.value; renderMetricsTable(); });
document.getElementById('metric').addEventListener('change', e => { state.metric = e.target.value; renderCurrentView(); });
document.getElementById('canal').addEventListener('change', e => { state.canal = e.target.value; renderCurrentView(); });
document.getElementById('catFilter').addEventListener('change', async e => { state.catFilter = e.target.value; state.subcatFilter = ''; state.selected = new Set(); await populateSubcatFilter(); await buildPicker(); renderCurrentView(); });
document.getElementById('subcatFilter').addEventListener('change', async e => { state.subcatFilter = e.target.value; state.selected = new Set(); await buildPicker(); renderCurrentView(); });
document.getElementById('search').addEventListener('input', async e => { state.search = e.target.value.trim(); await buildPicker(); renderCurrentView(); });
document.getElementById('loadWorstItems').addEventListener('click', loadWorstItems);
document.getElementById('selectAllBtn').addEventListener('click', selectAllEntities);
document.getElementById('clearAllBtn').addEventListener('click', clearAllEntities);
document.querySelectorAll('[data-summary-sort]').forEach(button => button.addEventListener('click', () => {
  const key = button.dataset.summarySort;
  if (state.summarySort.key === key) state.summarySort.direction = state.summarySort.direction === 'asc' ? 'desc' : 'asc';
  else state.summarySort = { key, direction: 'asc' };
  renderCurrentView();
}));
document.getElementById('downloadSummaryCsv').addEventListener('click', () => downloadTableCsv('summaryTable', 'resumen_entidades'));
document.getElementById('downloadMetricsCsv').addEventListener('click', () => downloadTableCsv('metricsTable', 'tabla_de_datos'));
document.getElementById('downloadElasticityCsv').addEventListener('click', () => downloadTableCsv('elasticityTable', 'simulador_elasticidad'));
document.getElementById('downloadForecastCsv').addEventListener('click', downloadForecastCsv);

document.getElementById('elPrecioActual').addEventListener('input', computeElasticity);
document.getElementById('elCostoActual').addEventListener('input', computeElasticity);
document.getElementById('elNuevoPrecio').addEventListener('input', syncFromNuevoPrecio);
document.getElementById('elPctCambioPrecio').addEventListener('input', syncFromPctCambio);
document.getElementById('forecastMetric').addEventListener('change', e => { state.forecastMetric = e.target.value; renderForecastChart(); });
document.getElementById('utility2027Metric').addEventListener('change', e => { state.utility2027Metric = e.target.value; renderUtility2027Chart(); });
function refreshScenarioControls() {
  document.querySelectorAll('[data-scenario-toggle]').forEach(toggle => {
    toggle.checked = state.scenarioVisibility[toggle.dataset.scenarioToggle];
  });
  const status = document.getElementById('scenarioStatus');
  if (!status) return;
  const active = [];
  if (state.scenarioVisibility.base) active.push('2027 base');
  if (state.scenarioVisibility.recommended) active.push(`2027 recomendado: elasticidad + costo -${RECOMMENDED_COST_IMPROVEMENT}% + descuento directo -${DIRECT_PRICE_DISCOUNT}%`);
  status.textContent = active.length ? `Activo: ${active.join(' + ')}` : 'Sin escenarios seleccionados';
}

document.querySelectorAll('[data-scenario-toggle]').forEach(toggle => toggle.addEventListener('change', e => {
  state.scenarioVisibility[e.target.dataset.scenarioToggle] = e.target.checked;
  refreshScenarioControls();
  // Los controles gobiernan las líneas 2027; 2026 permanece sin mejora de costo.
  if (state.view === 'grafica' || state.level === 'squad' || state.level === 'total_negocio') renderCurrentView();
  if (state.currentTableEntity) {
    renderUtility2027Chart();
    if (e.target.dataset.scenarioToggle === 'recommended' && e.target.checked) {
      requestAnimationFrame(() => document.getElementById('utility2027Wrap')?.scrollIntoView({ behavior: 'smooth', block: 'center' }));
    }
  }
}));

(async function init() {
  document.getElementById('pickerHint').textContent = 'Cargando...';
  const meta = await api('/api/meta', {});
  state.nMonths2026 = meta.n_months_2026;
  await populateTeamSelect();
  await populateCatFilter();
  await buildPicker();
  await renderCurrentView();
  refreshScenarioControls();
})();
