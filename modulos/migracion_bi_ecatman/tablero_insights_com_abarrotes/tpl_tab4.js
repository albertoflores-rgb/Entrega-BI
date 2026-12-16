// Tab 4: Diciembre 2026 — FCST aprobado y contexto comercial.
let selectedEvent = 'all';
let fcstChannel = 'com';
function setEventFilter(eventKey) {
  selectedEvent = eventKey;
  document.querySelectorAll('.event-filter').forEach(button => {
    const active = button.dataset.event === eventKey;
    button.className = `event-filter pill-input font-semibold ${active ? 'bg-blue-600 text-white' : 'bg-gray-100 hover:bg-gray-200'}`;
  });
  renderTab4(DATA4_ALL?.todos || {});
}
let fcstRows = [];
function setFcstChannel(channel) {
  fcstChannel = channel;
  document.getElementById('fcstComButton').className = `pill-input font-semibold ${channel === 'com' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'}`;
  document.getElementById('fcstBrickButton').className = `pill-input font-semibold ${channel === 'brick' ? 'bg-amber-500 text-white' : 'bg-gray-100 text-gray-500'}`;
  document.getElementById('fcstBrickNotice').classList.toggle('hidden', channel !== 'brick');
  renderFcstRows();
}
function renderDailyFcstDetail(row) {
  if (selectedEvent !== 'all' && selectedEvent !== 'total_mes') return '<p class="mt-2 text-xs text-amber-800">El payload diario disponible es MTD general; no se muestra como si fuera un diario específico del evento seleccionado.</p>';
  const daily = (DATA4_ALL?.todos?.daily_view?.categories || []).find(item => item.cat_nbr === row.cat_nbr);
  if (!daily) return '<p class="mt-2 text-xs text-gray-500">No hay detalle diario disponible para esta categoría.</p>';
  return `<div class="mt-3 overflow-x-auto"><p class="mb-1 text-xs font-semibold text-gray-700">Detalle diario .com / run-rate</p><table class="w-full text-xs"><thead><tr><th class="px-2 py-1 text-left">FCST diario</th><th class="px-2 py-1 text-right">Plan acumulado</th><th class="px-2 py-1 text-right">Real MTD</th><th class="px-2 py-1 text-right">Gap</th><th class="px-2 py-1 text-right">Avance</th><th class="px-2 py-1 text-right">Promedio diario</th><th class="px-2 py-1 text-right">Requerido diario restante</th></tr></thead><tbody><tr><td class="px-2 py-1">${fmtPesos(daily.fcst_daily)}</td><td class="px-2 py-1 text-right">${fmtPesos(daily.plan_to_date)}</td><td class="px-2 py-1 text-right">${fmtPesos(daily.actual_mtd)}</td><td class="px-2 py-1 text-right">${fmtPesos(daily.gap_to_date)}</td><td class="px-2 py-1 text-right">${daily.attainment_to_date == null ? '-' : `${(daily.attainment_to_date * 100).toFixed(1)}%`}</td><td class="px-2 py-1 text-right">${fmtPesos(daily.actual_daily_avg)}</td><td class="px-2 py-1 text-right">${fmtPesos(daily.required_daily_remaining)}</td></tr></tbody></table><p class="mt-1 text-[11px] text-gray-500">Detalle diario disponible como acumulado y ritmo diario; la fuente no contiene una fila histórica por cada fecha.</p></div>`;
}

function toggleFcstDetails(index) {
  const row = fcstRows[index];
  const target = document.getElementById('fcstDetails');
  if (!row) return;
  if (fcstChannel === 'brick') {
    target.innerHTML = `<div class="rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900"><strong>${row.cat_desc}</strong><div class="mt-1">El detalle por subcategoría Brick/Piso no puede calcularse: la fuente FCST actual no contiene Brick/Piso.</div></div>`;
    return;
  }
  const subcategories = (DATA4_ALL?.todos?.eventos_diciembre || []).filter(event => selectedEvent === 'all' || event.key === selectedEvent).flatMap(event =>
    (event.categorias || []).filter(item => item.cat_nbr === row.cat_nbr).map(item => ({ ...item, eventLabel: event.label }))
  );
  const detailRows = subcategories.length
    ? subcategories.map(item => `<tr><td class="px-2 py-1">${item.eventLabel}</td><td class="px-2 py-1">${item.sub_cat_desc || 'Sin subcategoría'}</td><td class="px-2 py-1 text-right font-mono">${fmtPesos(item.venta_ty)}</td><td class="px-2 py-1 text-right font-mono">${fmtPesos(item.venta_ly)}</td><td class="px-2 py-1 text-right">${fmtBrick(item.brick_ty)}</td><td class="px-2 py-1 text-right">${fmtBrick(item.brick_ly_comparable)}</td><td class="px-2 py-1 text-right">${badge(item.crecimiento)}</td><td class="px-2 py-1 text-right">${badge(item.brick_crecimiento)}</td></tr>`).join('')
    : '<tr><td colspan="7" class="px-2 py-2 text-gray-500">No hay desglose por subcategoría en el payload actual.</td></tr>';
  target.innerHTML = `<div class="rounded border border-blue-200 bg-blue-50 p-3 text-sm"><div class="flex flex-wrap items-center justify-between gap-2"><strong>${row.cat_desc}</strong><span>FCST .com: ${fmtPesos(row.fcst_dec)} · LY: ${fmtPesos(row.ly_dec)} · Brick TY: ${fmtBrick(eventCategoryFor(row)?.brick_ty)} · Brick LY comparable: ${fmtBrick(eventCategoryFor(row)?.brick_ly_comparable)} · Crec. Brick: ${badge(eventCategoryFor(row)?.brick_crecimiento)}</span></div><p class="mt-2 text-xs text-gray-600">Detalle operativo por subcategoría y evento; el FCST está disponible únicamente a nivel categoría.</p><div class="mt-2 overflow-x-auto"><table class="w-full text-xs"><thead><tr><th class="px-2 py-1 text-left">Evento</th><th class="px-2 py-1 text-left">Subcategoría</th><th class="px-2 py-1 text-right">TY .com</th><th class="px-2 py-1 text-right">LY .com comparable</th><th class="px-2 py-1 text-right">Brick TY</th><th class="px-2 py-1 text-right">Brick LY comparable</th><th class="px-2 py-1 text-right">Crec. .com</th><th class="px-2 py-1 text-right">Crec. Brick</th></tr></thead><tbody>${detailRows}</tbody></table></div>${renderDailyFcstDetail(row)}</div>`;
}
function eventCategoryFor(row) {
  const eventKey = selectedEvent === 'all' ? 'total_mes' : selectedEvent;
  const event = (DATA4_ALL?.todos?.eventos_diciembre || []).find(item => item.key === eventKey);
  return (event?.categorias || []).find(item => item.cat_nbr === row.cat_nbr) || null;
}
function fmtBrick(value) {
  return value == null ? '<span class="text-gray-500">N/D</span>' : fmtPesos(value);
}
function renderFcstRows() {
  const target = document.getElementById('december-fcst');
  const selected = (DATA4_ALL?.todos?.eventos_diciembre || []).find(event => event.key === selectedEvent);
  const isEventView = selectedEvent !== 'all' && selected;
  document.getElementById('fcstTitle').textContent = isEventView ? `Desempeño ${selected.label} por categoría` : 'FCST Diciembre por categoría';
  document.getElementById('fcstComHeader').textContent = isEventView ? `TY .com — ${selected.label}` : 'FCST .com';
  document.getElementById('fcstComLyHeader').textContent = isEventView ? `LY .com comparable — ${selected.label}` : 'LY .com comparable';
  target.innerHTML = fcstRows.map((c, index) => {
    const eventRow = eventCategoryFor(c);
    const comTy = isEventView ? eventRow?.venta_ty : c.fcst_dec;
    const comLy = isEventView ? eventRow?.venta_ly : c.ly_dec;
    const comGrowth = isEventView ? eventRow?.crecimiento : c.growth_needed;
    const brickTy = isEventView ? eventRow?.brick_ty : c.brick_ty;
    const brickLy = isEventView ? eventRow?.brick_ly_comparable : c.brick_ly_comparable;
    const brickGrowth = isEventView ? eventRow?.brick_crecimiento : c.brick_crecimiento;
    return `<tr class="cursor-pointer hover:bg-blue-50" tabindex="0" onclick="toggleFcstDetails(${index})" onkeydown="if(event.key === 'Enter' || event.key === ' ') toggleFcstDetails(${index})"><td class="px-3 py-1.5 font-medium">${c.cat_desc}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(comTy)}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(comLy)}</td><td class="px-3 py-1.5 text-right">${fmtBrick(brickTy)}</td><td class="px-3 py-1.5 text-right">${fmtBrick(brickLy)}</td><td class="px-3 py-1.5 text-right">${badge(comGrowth)}</td><td class="px-3 py-1.5 text-right">${badge(brickGrowth)}</td><td class="px-3 py-1.5 text-blue-700">Ver detalle</td></tr>`;
  }).join('');
}
function renderTab4(nov) {
  const categories = nov.categorias || [];
  const events = nov.eventos_diciembre || [];
  const visibleEvents = events.filter(event => selectedEvent === 'all' || event.key === selectedEvent);
  const totalDecember = events.find(e => e.key === 'total_mes');
  const summaryEvent = selectedEvent === 'all' ? totalDecember : events.find(e => e.key === selectedEvent);
  const fcstTotal = nov.kpis?.fcst_total;
  const attainment = summaryEvent && fcstTotal ? summaryEvent.venta_ty / fcstTotal : null;
  document.getElementById('december-total-summary').innerHTML = summaryEvent ? `
    <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
      <div><p class="section-title">Venta acumulada — ${summaryEvent.label}</p><p class="text-xs text-gray-500">Corte ${summaryEvent.fecha_ini} a ${summaryEvent.fecha_fin} · el filtro aplica a toda la hoja.</p></div>
      <span class="chip chip-gray">${summaryEvent.label}</span>
    </div>
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div><p class="text-xs text-gray-500">Venta acumulada TY</p><p class="text-2xl font-bold text-blue-700">${fmtPesos(summaryEvent.venta_ty)}</p></div>
      <div><p class="text-xs text-gray-500">FCST total diciembre</p><p class="text-2xl font-bold text-gray-800">${fmtPesos(fcstTotal)}</p></div>
      <div><p class="text-xs text-gray-500">Avance contra FCST</p><p class="text-2xl font-bold text-gray-800">${attainment == null ? '-' : `${(attainment * 100).toFixed(1)}%`}</p></div>
      <div><p class="text-xs text-gray-500">LY comparable · crecimiento</p><p class="text-lg font-bold text-gray-800">${fmtPesos(summaryEvent.venta_ly)} · ${badge(summaryEvent.crecimiento)}</p></div>
    </div>` : '';
  document.getElementById('december-events').innerHTML = visibleEvents.map(e => `<div class="card p-4"><p class="font-bold text-lg">${e.label}</p><p class="text-xs text-gray-500">${e.fecha_ini} a ${e.fecha_fin}</p><p class="text-2xl font-bold text-blue-700 mt-3">${fmtPesos(e.venta_ty)}</p><p class="text-xs text-gray-500">TY · LY comparable: ${fmtPesos(e.venta_ly)}</p><p class="mt-2">Crecimiento: ${badge(e.crecimiento)}</p></div>`).join('');
  fcstRows = categories;
  renderFcstRows();
}
renderTab4(DATA4_ALL?.todos || {});
setFcstChannel('com');
