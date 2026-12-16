// Tab 3: Diciembre 2026 — FCST aprobado y contexto comercial.
let selectedEvent = 'all';
let fcstChannel = 'com';
let fcstRows = [];

function setEventFilter(eventKey) {
  selectedEvent = eventKey;
  document.querySelectorAll('.event-filter').forEach(button => {
    const active = button.dataset.event === eventKey;
    button.className = `event-filter pill-input font-semibold ${active ? 'bg-blue-600 text-white' : 'bg-gray-100 hover:bg-gray-200'}`;
  });
  renderTab3();
}

function setFcstChannel(channel) {
  fcstChannel = channel;
  document.getElementById('fcstComButton').className = `pill-input font-semibold ${channel === 'com' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'}`;
  document.getElementById('fcstBrickButton').className = `pill-input font-semibold ${channel === 'brick' ? 'bg-amber-500 text-white' : 'bg-gray-100 text-gray-500'}`;
  document.getElementById('fcstBrickNotice').classList.toggle('hidden', channel !== 'brick');
  renderFcstRows();
}

function eventForCategory(row) {
  const key = selectedEvent === 'all' ? 'total_mes' : selectedEvent;
  const event = (DATA3_ALL.todos?.eventos_diciembre || []).find(item => item.key === key);
  return (event?.categorias || []).find(item => item.cat_nbr === row.cat_nbr) || null;
}

function renderFcstRows() {
  const selected = (DATA3_ALL.todos?.eventos_diciembre || []).find(event => event.key === selectedEvent);
  const eventView = selectedEvent !== 'all' && selected;
  document.getElementById('fcstTitle').textContent = eventView ? `Desempeño ${selected.label} por categoría` : 'FCST Diciembre por categoría';
  document.getElementById('fcstComHeader').textContent = eventView ? `TY .com — ${selected.label}` : 'FCST .com';
  document.getElementById('fcstComLyHeader').textContent = eventView ? `LY .com comparable — ${selected.label}` : 'LY .com comparable';
  document.getElementById('december-fcst').innerHTML = fcstRows.map((row, index) => {
    const event = eventForCategory(row);
    const ty = eventView ? event?.venta_ty : row.fcst_dec;
    const ly = eventView ? event?.venta_ly : row.ly_dec;
    const growth = eventView ? event?.crecimiento : row.growth_needed;
    const brickTy = eventView ? event?.brick_ty : row.brick_ty;
    const brickLy = eventView ? event?.brick_ly_comparable : row.brick_ly_comparable;
    const brickGrowth = eventView ? event?.brick_crecimiento : row.brick_crecimiento;
    return `<tr class="cursor-pointer hover:bg-blue-50" onclick="toggleFcstDetails(${index})"><td class="px-3 py-1.5 font-medium">${row.cat_desc}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(ty)}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(ly)}</td><td class="px-3 py-1.5 text-right">${fmtPesos(brickTy)}</td><td class="px-3 py-1.5 text-right">${fmtPesos(brickLy)}</td><td class="px-3 py-1.5 text-right">${badge(growth)}</td><td class="px-3 py-1.5 text-right">${badge(brickGrowth)}</td><td class="px-3 py-1.5 text-blue-700">Ver detalle</td></tr>`;
  }).join('');
}

function toggleFcstDetails(index) {
  const row = fcstRows[index];
  const eventFilter = selectedEvent === 'all' ? 'total_mes' : selectedEvent;
  const events = (DATA3_ALL.todos?.eventos_diciembre || []).filter(event => eventFilter === 'all' || event.key === eventFilter);
  const subcategories = events.flatMap(event => (event.categorias || []).filter(item => item.cat_nbr === row.cat_nbr).map(item => ({ ...item, eventLabel: event.label })));
  const rows = subcategories.length ? subcategories.map(item => `<tr><td>${item.eventLabel}</td><td>${item.sub_cat_desc || '-'}</td><td class="text-right">${fmtPesos(item.venta_ty)}</td><td class="text-right">${fmtPesos(item.venta_ly)}</td><td class="text-right">${fmtPesos(item.brick_ty)}</td><td class="text-right">${fmtPesos(item.brick_ly_comparable)}</td><td class="text-right">${badge(item.crecimiento)}</td></tr>`).join('') : '<tr><td colspan="7">No hay desglose de subcategoría para este evento.</td></tr>';
  document.getElementById('fcstDetails').innerHTML = `<div class="rounded border border-blue-200 bg-blue-50 p-3 text-sm"><strong>${row.cat_desc}</strong><p class="text-xs text-gray-600 mt-1">FCST disponible a nivel categoría; detalle operativo por subcategoría. Brick/Piso no está en la fuente.</p><div class="overflow-x-auto mt-2"><table class="w-full text-xs"><thead><tr><th>Evento</th><th>Subcategoría</th><th>TY .com</th><th>LY .com comparable</th><th>Brick TY</th><th>Brick LY comparable</th><th>Crec. .com</th></tr></thead><tbody>${rows}</tbody></table></div></div>`;
}

function renderTab3() {
  if (DATA3_ALL.disponible === false) {
    document.getElementById('tab3-unavailable').style.display = 'block';
    document.getElementById('tab3-unavailable-motivo').textContent = DATA3_ALL.motivo || 'Datos no disponibles.';
    document.getElementById('tab3-content').style.display = 'none';
    return;
  }
  const all = DATA3_ALL.todos || {};
  const events = all.eventos_diciembre || [];
  const summary = selectedEvent === 'all' ? events.find(e => e.key === 'total_mes') : events.find(e => e.key === selectedEvent);
  document.getElementById('december-total-summary').innerHTML = summary ? `<div class="flex flex-wrap items-center justify-between gap-3 mb-4"><div><p class="section-title">Venta acumulada — ${summary.label}</p><p class="text-xs text-gray-500">${summary.fecha_ini} a ${summary.fecha_fin} · el filtro aplica a toda la hoja.</p></div><span class="chip chip-gray">${summary.label}</span></div><div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"><div><p class="text-xs text-gray-500">Venta TY</p><p class="text-2xl font-bold text-blue-700">${fmtPesos(summary.venta_ty)}</p></div><div><p class="text-xs text-gray-500">FCST total diciembre</p><p class="text-2xl font-bold">${fmtPesos(all.kpis?.fcst_total)}</p></div><div><p class="text-xs text-gray-500">Avance contra FCST</p><p class="text-2xl font-bold">${all.kpis?.fcst_total ? `${(summary.venta_ty / all.kpis.fcst_total * 100).toFixed(1)}%` : '-'}</p></div><div><p class="text-xs text-gray-500">LY comparable · crecimiento</p><p class="text-lg font-bold">${fmtPesos(summary.venta_ly)} · ${badge(summary.crecimiento)}</p></div></div>` : '';
  const visible = events.filter(event => selectedEvent === 'all' || event.key === selectedEvent);
  document.getElementById('december-events').innerHTML = visible.map(event => `<div class="card p-4"><p class="font-bold text-lg">${event.label}</p><p class="text-xs text-gray-500">${event.fecha_ini} a ${event.fecha_fin}</p><p class="text-2xl font-bold text-blue-700 mt-3">${fmtPesos(event.venta_ty)}</p><p class="text-xs text-gray-500">TY · LY comparable: ${fmtPesos(event.venta_ly)}</p><p class="mt-2">Crecimiento: ${badge(event.crecimiento)}</p></div>`).join('');
  fcstRows = all.categorias || [];
  renderFcstRows();
}

renderTab3();
setFcstChannel('com');