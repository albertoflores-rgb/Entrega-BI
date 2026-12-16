// ===== TAB 2: Explorador BQ =====
const EXP_LABELS = {
  Item_Nbr: 'Item #', Item_Desc_1: 'Descripción', Cat_Desc: 'Categoría',
  Sub_Cat_Desc: 'Subcategoría', Proveedor: 'Proveedor', Tipo: 'Tipo',
  Costo_Unit: 'Costo Unitario',
  Status: 'Status', Semaforo_OH: 'Inventario',
  Top_L7D_Cat: 'Top L7D (Cat)',
  Inv_Pzas_Total: 'Inv. Pzas Total', Inv_MXN_Total: 'Inv. Valor $',
  Club_con_Inventario: 'Tiendas con Inv.', Precio_Venta: 'Precio',
  Inventario_DSV: 'Inventario DSV', DSV_Proveedor: 'Proveedor DSV', DSV_Costo: 'Costo DSV',
  Piso_Pzas_YTD: 'Piso YTD (pzas)', Piso_Pesos_YTD: 'Piso YTD $',
  Com_Pzas_YTD: '.com YTD (pzas)', Com_Pesos_YTD: '.com YTD $',
  Crecimiento_Piso_Pesos_YTD: 'Crec Piso YTD', Crecimiento_Com_Pesos_YTD: 'Crec .com YTD',
  Share_Com_YTD: 'Share .com YTD',
  Piso_Pzas_MTD: 'Piso MTD (pzas)', Piso_Pesos_MTD: 'Piso MTD $',
  Com_Pzas_MTD: '.com MTD (pzas)', Com_Pesos_MTD: '.com MTD $',
  Crecimiento_Piso_Pesos_MTD: 'Crec Piso MTD', Crecimiento_Com_Pesos_MTD: 'Crec .com MTD',
  Share_Com_MTD: 'Share .com MTD',
  Piso_Pzas_L7D: 'Piso L7D (pzas)', Piso_Pesos_L7D: 'Piso L7D $',
  Com_Pzas_L7D: '.com L7D (pzas)', Com_Pesos_L7D: '.com L7D $',
  Crecimiento_Piso_Pesos_L7D: 'Crec Piso L7D', Crecimiento_Com_Pesos_L7D: 'Crec .com L7D',
  Share_Com_L7D: 'Share .com L7D',
  Diferenciador_Venta_MTD: 'Mejor crecimiento MTD',
  Diferenciador_Venta_L7D: 'Mejor crecimiento L7D',
  Piezas_Orden_Com_MTD: 'Piezas por orden .com MTD',
  Tipo_Socio_Estimado: 'Socio estimado',
  Margen_Inicial_Retail_YTD: 'Margen inicial YTD $', Margen_Inicial_Costo_YTD: 'Costo inicial YTD $', Margen_Inicial_Pct_YTD: 'Margen inicial YTD %',
  Margen_Sostenido_Retail_YTD: 'Margen sostenido YTD $', Margen_Sostenido_Costo_YTD: 'Costo margen sostenido YTD $', Margen_Sostenido_Pct_YTD: 'Margen sostenido YTD %',
  Margen_Inicial_Retail_MTD: 'Margen inicial MTD $', Margen_Inicial_Costo_MTD: 'Costo inicial MTD $', Margen_Inicial_Pct_MTD: 'Margen inicial MTD %',
  Margen_Sostenido_Retail_MTD: 'Margen sostenido MTD $', Margen_Sostenido_Costo_MTD: 'Costo margen sostenido MTD $', Margen_Sostenido_Pct_MTD: 'Margen sostenido MTD %',
  Margen_Inicial_Retail_L7D: 'Margen inicial L7D $', Margen_Inicial_Costo_L7D: 'Costo inicial L7D $', Margen_Inicial_Pct_L7D: 'Margen inicial L7D %',
  Margen_Sostenido_Retail_L7D: 'Margen sostenido L7D $', Margen_Sostenido_Costo_L7D: 'Costo margen sostenido L7D $', Margen_Sostenido_Pct_L7D: 'Margen sostenido L7D %',
  Piso_Pzas_Q1_2026: 'Piso Q1 2026 (pzas)', Piso_Pesos_Q1_2026: 'Piso Q1 2026 $',
  Com_Pzas_Q1_2026: '.com Q1 2026 (pzas)', Com_Pesos_Q1_2026: '.com Q1 2026 $',
  Piso_Pzas_Q2_2026: 'Piso Q2 2026 (pzas)', Piso_Pesos_Q2_2026: 'Piso Q2 2026 $',
  Com_Pzas_Q2_2026: '.com Q2 2026 (pzas)', Com_Pesos_Q2_2026: '.com Q2 2026 $',
  Piso_Pzas_Q3_2026: 'Piso Q3 2026 (pzas)', Piso_Pesos_Q3_2026: 'Piso Q3 2026 $',
  Com_Pzas_Q3_2026: '.com Q3 2026 (pzas)', Com_Pesos_Q3_2026: '.com Q3 2026 $',
  Piso_Pzas_Q4_2026: 'Piso Q4 2026 (pzas)', Piso_Pesos_Q4_2026: 'Piso Q4 2026 $',
  Com_Pzas_Q4_2026: '.com Q4 2026 (pzas)', Com_Pesos_Q4_2026: '.com Q4 2026 $',
};
const EXP_PCT_COLS = new Set([
  'Crecimiento_Piso_Pesos_YTD', 'Crecimiento_Com_Pesos_YTD',
  'Crecimiento_Piso_Pesos_MTD', 'Crecimiento_Com_Pesos_MTD',
  'Crecimiento_Piso_Pesos_L7D', 'Crecimiento_Com_Pesos_L7D', 'Piezas_Orden_Com_MTD',
  'Margen_Inicial_Pct_YTD', 'Margen_Sostenido_Pct_YTD',
  'Margen_Inicial_Pct_MTD', 'Margen_Sostenido_Pct_MTD',
  'Margen_Inicial_Pct_L7D', 'Margen_Sostenido_Pct_L7D',
]);
const EXP_SHARE_COLS = new Set(['Share_Com_YTD', 'Share_Com_MTD', 'Share_Com_L7D']);
const EXP_MONEY_COLS = new Set([
  'Precio_Venta', 'Costo_Unit', 'Inv_MXN_Total', 'DSV_Costo',
  'Margen_Inicial_Retail_YTD', 'Margen_Inicial_Costo_YTD', 'Margen_Sostenido_Retail_YTD', 'Margen_Sostenido_Costo_YTD',
  'Margen_Inicial_Retail_MTD', 'Margen_Inicial_Costo_MTD', 'Margen_Sostenido_Retail_MTD', 'Margen_Sostenido_Costo_MTD',
  'Margen_Inicial_Retail_L7D', 'Margen_Inicial_Costo_L7D', 'Margen_Sostenido_Retail_L7D', 'Margen_Sostenido_Costo_L7D',
  'Piso_Pesos_YTD', 'Com_Pesos_YTD', 'Piso_Pesos_MTD', 'Com_Pesos_MTD',
  'Piso_Pesos_L7D', 'Com_Pesos_L7D',
  'Piso_Pesos_Q1_2026', 'Com_Pesos_Q1_2026', 'Piso_Pesos_Q2_2026', 'Com_Pesos_Q2_2026',
  'Piso_Pesos_Q3_2026', 'Com_Pesos_Q3_2026', 'Piso_Pesos_Q4_2026', 'Com_Pesos_Q4_2026',
]);
const EXP_BOOL_COLS = new Set([]);

// Descriptor de como totalizar cada columna en la fila de totales (refleja
// SIEMPRE el conjunto filtrado completo, no solo la pagina visible).
const EXP_TOTALS_TYPE = {
  Inv_Pzas_Total: 'sum_pzas', Inv_MXN_Total: 'sum_money',
  Club_con_Inventario: 'avg_int', Precio_Venta: 'avg_money',
  Inventario_DSV: 'sum_pzas',
  Piso_Pzas_YTD: 'sum_pzas', Piso_Pesos_YTD: 'sum_money',
  Com_Pzas_YTD: 'sum_pzas', Com_Pesos_YTD: 'sum_money',
  Crecimiento_Piso_Pesos_YTD: 'growth_exact:Piso_Pesos_YTD:Piso_Pesos_YTDLY',
  Crecimiento_Com_Pesos_YTD: 'growth_exact:Com_Pesos_YTD:Com_Pesos_YTDLY',
  Share_Com_YTD: 'share:Com_Pesos_YTD:Piso_Pesos_YTD',
  Piso_Pzas_MTD: 'sum_pzas', Piso_Pesos_MTD: 'sum_money',
  Com_Pzas_MTD: 'sum_pzas', Com_Pesos_MTD: 'sum_money',
  Crecimiento_Piso_Pesos_MTD: 'growth_exact:Piso_Pesos_MTD:Piso_Pesos_MTDLY',
  Crecimiento_Com_Pesos_MTD: 'growth_exact:Com_Pesos_MTD:Com_Pesos_MTDLY',
  Share_Com_MTD: 'share:Com_Pesos_MTD:Piso_Pesos_MTD',
  Piso_Pzas_L7D: 'sum_pzas', Piso_Pesos_L7D: 'sum_money',
  Com_Pzas_L7D: 'sum_pzas', Com_Pesos_L7D: 'sum_money',
  Crecimiento_Piso_Pesos_L7D: 'growth_exact:Piso_Pesos_L7D:Piso_Pesos_L7DLY',
  Crecimiento_Com_Pesos_L7D: 'growth_exact:Com_Pesos_L7D:Com_Pesos_L7DLY',
  Share_Com_L7D: 'share:Com_Pesos_L7D:Piso_Pesos_L7D',
  Piso_Pzas_Q1_2026: 'sum_pzas', Piso_Pesos_Q1_2026: 'sum_money', Com_Pzas_Q1_2026: 'sum_pzas', Com_Pesos_Q1_2026: 'sum_money',
  Piso_Pzas_Q2_2026: 'sum_pzas', Piso_Pesos_Q2_2026: 'sum_money', Com_Pzas_Q2_2026: 'sum_pzas', Com_Pesos_Q2_2026: 'sum_money',
  Piso_Pzas_Q3_2026: 'sum_pzas', Piso_Pesos_Q3_2026: 'sum_money', Com_Pzas_Q3_2026: 'sum_pzas', Com_Pesos_Q3_2026: 'sum_money',
  Piso_Pzas_Q4_2026: 'sum_pzas', Piso_Pesos_Q4_2026: 'sum_money', Com_Pzas_Q4_2026: 'sum_pzas', Com_Pesos_Q4_2026: 'sum_money',
  // En_Parrilla/Promo_Vigente no aplican aqui (equipo sin parrilla/promos todavia).
};

function expBuildTotals(rows) {
  const idx = expColIdx;
  const col = c => rows.map(r => r[idx[c]]);
  const html = visibleCols.map((c, i) => {
    if (i === 0) return `<td class="px-3 py-1.5 text-left">TOTAL (${rows.length.toLocaleString('es-MX')} items)</td>`;
    const type = EXP_TOTALS_TYPE[c];
    if (!type) return '<td class="px-3 py-1.5">-</td>';
    if (type === 'sum_pzas') {
      const v = sumOrNull(col(c));
      return `<td class="px-3 py-1.5 text-right">${v == null ? '-' : Math.round(v).toLocaleString('es-MX')}</td>`;
    }
    if (type === 'sum_money') {
      return `<td class="px-3 py-1.5 text-right">${fmtPesos(sumOrNull(col(c)))}</td>`;
    }
    if (type === 'avg_money') {
      return `<td class="px-3 py-1.5 text-right">${fmtPesos(avgOrNull(col(c)))} <span class="font-normal text-xs">(prom)</span></td>`;
    }
    if (type === 'avg_int') {
      const v = avgOrNull(col(c));
      return `<td class="px-3 py-1.5 text-right">${v == null ? '-' : v.toFixed(1)} <span class="font-normal text-xs">(prom)</span></td>`;
    }
    if (type === 'count_bool') {
      const vals = col(c);
      const n = vals.filter(v => v === true).length;
      return `<td class="px-3 py-1.5 text-right">${n}/${vals.length}</td>`;
    }
    if (type.startsWith('growth_exact:')) {
      const [, tyCol, lyCol] = type.split(':');
      const g = exactGrowth(col(tyCol), col(lyCol));
      return `<td class="px-3 py-1.5 text-right">${badge(g)}</td>`;
    }
    if (type.startsWith('share:')) {
      const [, comCol, pisoCol] = type.split(':');
      const sumCom = sumOrNull(col(comCol)) || 0;
      const sumPiso = sumOrNull(col(pisoCol)) || 0;
      const share = (sumCom + sumPiso) > 0 ? sumCom / (sumCom + sumPiso) : null;
      return `<td class="px-3 py-1.5 text-right"><span class="badge-flat">${fmtPct(share).replace('+','')}</span></td>`;
    }
    return '<td class="px-3 py-1.5">-</td>';
  }).join('');
  document.getElementById('explorerFoot').innerHTML = `<tr class="totals-row">${html}</tr>`;
}

const rawExpCols = DATA2.columns;
// DATA2 es posicional: algunos campos 2YS llegan repetidos. Desambiguamos
// cada ocurrencia para que el ultimo duplicado no pise al primero.
const expCols = rawExpCols.map((col, i) => {
  const previous = rawExpCols.slice(0, i).filter(value => value === col).length;
  return previous ? `${col}__${previous + 1}` : col;
});
const expColIdx = Object.fromEntries(expCols.map((c, i) => [c, i]));
const expBaseCol = c => String(c).replace(/__\d+$/, '');
const expLabel = c => {
  const base = expBaseCol(c);
  const match = String(c).match(/__(\d+)$/);
  return `${EXP_LABELS[base] || base}${match ? ` (${match[1]})` : ''}`;
};
const HIDDEN_FIELDS = new Set(DATA2.hidden_fields || []);
const visibleCols = expCols.filter((c, i) => !HIDDEN_FIELDS.has(rawExpCols[i]));

const expState = {
  filters: {},   // { field: Set<string> } -- vacio/ausente = sin filtro (todos)
  search: '',
  sortCol: 'Com_Pesos_MTD',
  sortDir: 'desc',
  page: 1,
  pageSize: 50,
  view: 'items',
};

const SUPPLIER_METRIC_COLS = new Set(DATA2.numeric_fields.filter(col => !HIDDEN_FIELDS.has(col)));
const SUPPLIER_LABELS = {
  Inv_Pzas_Total: 'Inv. Pzas Total', Inv_MXN_Total: 'Inv. Valor $',
  Club_con_Inventario: 'Tiendas con Inv.', Precio_Venta: 'Precio prom.',
  Inventario_DSV: 'Inv. DSV', DSV_Costo: 'Costo DSV', Impresiones_Adobe: 'Impresiones Adobe',
};

function supplierLabel(col) {
  return SUPPLIER_LABELS[expBaseCol(col)] || EXP_LABELS[expBaseCol(col)] || expBaseCol(col);
}

function supplierValue(col, supplierRows) {
  const values = supplierRows.map(row => row[expColIdx[col]]);
  if (col.startsWith('Crecimiento_')) {
    const tyCol = col.replace('Crecimiento_', '');
    const lyCol = `${tyCol}LY`;
    return badge(exactGrowth(
      supplierRows.map(row => row[expColIdx[tyCol]]),
      supplierRows.map(row => row[expColIdx[lyCol]])
    ));
  }
  if (col.startsWith('Share_Com_')) {
    const period = col.replace('Share_Com_', '');
    const com = sumOrNull(supplierRows.map(row => row[expColIdx[`Com_Pesos_${period}`]])) || 0;
    const piso = sumOrNull(supplierRows.map(row => row[expColIdx[`Piso_Pesos_${period}`]])) || 0;
    return `<span class="badge-flat">${fmtPct((com + piso) ? com / (com + piso) : null).replace('+','')}</span>`;
  }
  const nums = values.filter(v => typeof v === 'number');
  if (!nums.length) return '-';
  const avg = new Set(['Club_con_Inventario', 'Precio_Venta', 'DSV_Costo']).has(col);
  if (EXP_MONEY_COLS.has(col) || col === 'DSV_Costo') return fmtPesos(avg ? avgOrNull(nums) : sumOrNull(nums));
  if (avg) return `${avgOrNull(nums).toFixed(1)} <span class="font-normal text-xs">(prom)</span>`;
  return Math.round(sumOrNull(nums)).toLocaleString('es-MX');
}

function expSetView(view) {
  expState.view = view;
  document.getElementById('itemExplorer').classList.toggle('hidden', view !== 'items');
  document.getElementById('supplierSummary').classList.toggle('hidden', view !== 'suppliers');
  document.getElementById('explorerItemsView').className = `pill-input font-semibold ${view === 'items' ? 'bg-blue-600 text-white' : 'bg-gray-100 hover:bg-gray-200'}`;
  document.getElementById('explorerSupplierView').className = `pill-input font-semibold ${view === 'suppliers' ? 'bg-blue-600 text-white' : 'bg-gray-100 hover:bg-gray-200'}`;
  if (view === 'suppliers') expRenderSuppliers();
}

let supplierDownloadGroups = [];

function expRenderSuppliers() {
  const rows = expFilteredRows();
  const providerIdx = expColIdx.Proveedor;
  const metricCols = visibleCols.filter(col => SUPPLIER_METRIC_COLS.has(expBaseCol(col)));
  const groups = new Map();
  rows.forEach(row => {
    const name = row[providerIdx] || 'Sin proveedor';
    if (!groups.has(name)) groups.set(name, []);
    groups.get(name).push(row);
  });
  const data = [...groups.entries()].sort((a, b) => b[1].length - a[1].length);
  supplierDownloadGroups = data;
  document.getElementById('supplierCount').textContent = `${data.length.toLocaleString('es-MX')} proveedores · ${rows.length.toLocaleString('es-MX')} items`;
  document.getElementById('supplierHead').innerHTML = `<tr>${[['Proveedor', 'Proveedor'], ['items', 'Items'], ['download', 'Descarga'], ...metricCols.map(col => [col, supplierLabel(col)])].map(([key, label]) => `<th class="px-3 py-2 ${key === 'Proveedor' ? 'text-left' : 'text-right'}">${label}</th>`).join('')}</tr>`;
  document.getElementById('supplierBody').innerHTML = data.map(([name, supplierRows], supplierIndex) => `<tr class="border-b border-gray-100">
    <td class="px-3 py-1.5 text-left font-semibold">${name}</td>
    <td class="px-3 py-1.5 text-right">${supplierRows.length.toLocaleString('es-MX')}</td>
    <td class="px-3 py-1.5 text-right"><button type="button" class="pill-input bg-green-600 text-white hover:bg-green-700" onclick="expDownloadSupplier(${supplierIndex})">CSV</button></td>
    ${metricCols.map(col => `<td class="px-3 py-1.5 text-right">${supplierValue(col, supplierRows)}</td>`).join('')}
  </tr>`).join('');
}


function expFormatCell(col, val) {
  if (val == null) return '<span class="text-gray-300">-</span>';
  if (col.startsWith('Diferenciador_Venta_')) {
    const chipClass = val === 'Mejor crecimiento .com' ? 'chip-green' : val === 'Mejor crecimiento piso' ? 'chip-blue' : 'chip-gray';
    return `<span class="chip ${chipClass}">${val}</span>`;
  }
  if (col === 'Tipo_Socio_Estimado') {
    const chipClass = val === 'Socio de negocio' ? 'chip-blue' : 'chip-green';
    return `<span class="chip ${chipClass}">${val}</span>`;
  }
  if (EXP_BOOL_COLS.has(col)) return val ? '<span class="chip chip-green">Sí</span>' : '<span class="chip chip-gray">No</span>';
  if (EXP_PCT_COLS.has(col)) return badge(val);
  if (EXP_SHARE_COLS.has(col)) return `<span class="badge-flat">${fmtPct(val).replace('+','')}</span>`;
  if (EXP_MONEY_COLS.has(col)) return fmtPesos(val);
  if (col === 'Semaforo_OH') return `<span class="chip ${semColor(val)}">${val}</span>`;
  if (typeof val === 'number') return val.toLocaleString('es-MX');
  return val;
}

// ===== Filtros multi-select (checkboxes) -- un solo componente para
// TODOS los campos de DATA2.filter_fields (Categoria/Subcategoria/
// Proveedor/Tipo/Status/Inventario), agregado 03-sep-2026 a peticion de
// Alberto ("esto para todos" -- vive en el template compartido, asi que
// aplica automaticamente a los 6 equipos + Total Departamentos en el
// proximo build, sin tocar nada por equipo).
function expBuildFilters() {
  const box = document.getElementById('explorerFilters');
  let html = '';
  DATA2.filter_fields.forEach(f => {
    if (!expState.filters[f]) expState.filters[f] = new Set();
    const opts = DATA2.filter_options[f] || [];
    html += `
      <div class="ms-filter" data-field="${f}">
        <label class="text-xs text-gray-500 block mb-0.5">${EXP_LABELS[f] || f}</label>
        <button type="button" class="ms-btn" onclick="expToggleDropdown('${f}')">
          <span class="ms-btn-label">Todos</span><span>\u25be</span>
        </button>
        <div class="ms-panel hidden" id="msPanel_${f}">
          <div class="ms-panel-actions">
            <button type="button" onclick="expSelectAllOpts('${f}')">Todos</button>
            <button type="button" onclick="expClearOpts('${f}')">Ninguno</button>
          </div>
          <div class="ms-list">
            ${opts.map(o => `
              <label class="ms-item">
                <input type="checkbox" value="${String(o).replace(/"/g, '&quot;')}" onchange="expOnCheckToggle('${f}', this)">
                <span class="truncate">${o}</span>
              </label>`).join('')}
          </div>
        </div>
      </div>`;
  });
  html += `<div><label class="text-xs text-gray-500 block mb-0.5">Buscar (descripci\u00f3n / item#)</label>
    <input type="text" class="pill-input" id="explorerSearch" placeholder="ej. NESCAFE, 214464..." oninput="expOnSearch(this)"></div>`;
  box.innerHTML = html;
  DATA2.filter_fields.forEach(f => expUpdateBtnLabel(f));
}

function expToggleDropdown(field) {
  document.querySelectorAll('.ms-panel').forEach(p => {
    if (p.id !== `msPanel_${field}`) p.classList.add('hidden');
  });
  document.getElementById(`msPanel_${field}`).classList.toggle('hidden');
}

document.addEventListener('click', e => {
  if (!e.target.closest('.ms-filter')) {
    document.querySelectorAll('.ms-panel').forEach(p => p.classList.add('hidden'));
  }
});

function expOnCheckToggle(field, checkbox) {
  const set = expState.filters[field];
  if (checkbox.checked) set.add(checkbox.value);
  else set.delete(checkbox.value);
  expUpdateBtnLabel(field);
  expState.page = 1;
  expRender();
}

function expSelectAllOpts(field) {
  const opts = (DATA2.filter_options[field] || []).map(String);
  expState.filters[field] = new Set(opts);
  document.querySelectorAll(`#msPanel_${field} input[type="checkbox"]`).forEach(cb => { cb.checked = true; });
  expUpdateBtnLabel(field);
  expState.page = 1;
  expRender();
}

function expClearOpts(field) {
  expState.filters[field] = new Set();
  document.querySelectorAll(`#msPanel_${field} input[type="checkbox"]`).forEach(cb => { cb.checked = false; });
  expUpdateBtnLabel(field);
  expState.page = 1;
  expRender();
}

function expUpdateBtnLabel(field) {
  const filterEl = document.querySelector(`.ms-filter[data-field="${field}"]`);
  if (!filterEl) return;
  const label = filterEl.querySelector('.ms-btn-label');
  const n = (expState.filters[field] || new Set()).size;
  label.textContent = n === 0 ? 'Todos' : `${n} seleccionado${n === 1 ? '' : 's'}`;
}

function expOnSearch(input) {
  expState.search = input.value.trim().toUpperCase();
  expState.page = 1;
  expRender();
}

function expBuildHead() {
  const head = document.getElementById('explorerHead');
  head.innerHTML = '<tr>' + visibleCols.map(c => {
    const isNumeric = DATA2.numeric_fields.includes(c);
    const arrow = expState.sortCol === c ? (expState.sortDir === 'asc' ? ' \u25b2' : ' \u25bc') : '';
    const cls = isNumeric ? 'sortable text-right' : 'sortable text-left';
    return `<th class="px-3 py-2 ${cls}" onclick="expOnSort('${c}')">${expLabel(c)}${arrow}</th>`;
  }).join('') + '</tr>';
}

function expOnSort(col) {
  if (expState.sortCol === col) {
    expState.sortDir = expState.sortDir === 'desc' ? 'asc' : 'desc';
  } else {
    expState.sortCol = col;
    expState.sortDir = DATA2.numeric_fields.includes(col) ? 'desc' : 'asc';
  }
  expRender();
}

function expFilteredRows() {
  const idx = expColIdx;
  let rows = DATA2.rows;
  for (const [field, valueSet] of Object.entries(expState.filters)) {
    if (!valueSet || valueSet.size === 0) continue;
    const i = idx[field];
    rows = rows.filter(r => valueSet.has(String(r[i])));
  }
  if (expState.search) {
    const di = idx['Item_Desc_1'], ni = idx['Item_Nbr'];
    rows = rows.filter(r => String(r[di]).toUpperCase().includes(expState.search) || String(r[ni]).includes(expState.search));
  }
  return rows;
}

function expSortRows(rows) {
  const i = expColIdx[expState.sortCol];
  const dir = expState.sortDir === 'asc' ? 1 : -1;
  return [...rows].sort((a, b) => {
    let av = a[i], bv = b[i];
    if (av == null) av = -Infinity;
    if (bv == null) bv = -Infinity;
    if (typeof av === 'string') return av.localeCompare(bv) * dir;
    return (av - bv) * dir;
  });
}

let monthlyTrendChart;
let monthlyTrendUnitsChart;
let monthlyTrendYear = 'all';
const MONTH_LABELS = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
const TREND_COLORS = { com: '#0053e2', piso: '#8a5a00', com2025: '#4f79b7', piso2025: '#8a6a22' };

function trendRecords() {
  return (DATA2.monthly_trend || []).map(v => {
    const match = String(v.label || '').match(/^(\d{4})-(\d{2})$/);
    return match ? { ...v, year: Number(match[1]), month: Number(match[2]) } : null;
  }).filter(Boolean);
}

function trendValue(records, year, month, key) {
  const row = records.find(v => v.year === year && v.month === month);
  return row && row[key] != null ? row[key] : null;
}

function trendGrowth(records, year, month, key) {
  if (year !== 2026) return null; // 2025 no tiene LY en este payload.
  const ty = trendValue(records, 2026, month, key);
  const ly = trendValue(records, 2025, month, key);
  return ty != null && ly != null && ly !== 0 ? (ty - ly) / ly : null;
}

function trendTooltipLabel(context) {
  const value = context.raw;
  if (value == null) return `${context.dataset.label}: N/D (sin LY comparable)`;
  if (context.dataset.yAxisID === 'yGrowth') return `${context.dataset.label}: ${(value * 100).toFixed(1)}% vs LY`;
  if (context.dataset.yAxisID === 'yUnits') return `${context.dataset.label}: ${Math.round(value).toLocaleString('es-MX')} piezas`;
  return `${context.dataset.label}: $${Math.round(value).toLocaleString('es-MX')}`;
}

function trendChartOptions(title, axes) {
  return { responsive: true, maintainAspectRatio: false, interaction: { mode: 'index', intersect: false },
    plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, padding: 12, font: { size: 11 } } }, title: { display: true, text: title, font: { size: 13 } }, tooltip: { callbacks: { label: trendTooltipLabel } } },
    scales: axes,
  };
}

function renderMonthlyTrend() {
  const records = trendRecords();
  const selected = monthlyTrendYear;
  const years = selected === 'all' ? [2025, 2026] : [Number(selected)];
  const labels = MONTH_LABELS;
  const hasPartial = records.some(v => v.year === 2026 && v.month === 11);
  const hasDecemberMtd = records.some(v => v.year === 2026 && v.month === 12 && v.is_mtd);
  const source = document.getElementById('monthlyTrendSource');
  source.textContent = records.length
    ? `2025 completo · 2026 Ene-Dic${hasPartial ? ' · Nov con corte vigente' : ''}${hasDecemberMtd ? ' · Dic MTD vs LY MTD' : ''}`
    : 'Histórico mensual no disponible';
  monthlyTrendChart?.destroy(); monthlyTrendUnitsChart?.destroy();
  if (!records.length || typeof Chart === 'undefined') return;

  const salesDatasets = [];
  const unitsDatasets = [];
  years.forEach(year => {
    const suffix = year === 2025 ? ' 2025' : ' 2026';
    salesDatasets.push({ label: `.com $${suffix}`, data: labels.map((_, i) => trendValue(records, year, i + 1, 'com')), borderColor: year === 2025 ? TREND_COLORS.com2025 : TREND_COLORS.com, backgroundColor: year === 2025 ? TREND_COLORS.com2025 : TREND_COLORS.com, borderDash: year === 2025 ? [5, 4] : [], tension: .25, spanGaps: false, yAxisID: 'yCom' });
    salesDatasets.push({ label: `Brick/Piso $${suffix}`, data: labels.map((_, i) => trendValue(records, year, i + 1, 'piso')), borderColor: year === 2025 ? TREND_COLORS.piso2025 : TREND_COLORS.piso, backgroundColor: year === 2025 ? TREND_COLORS.piso2025 : TREND_COLORS.piso, borderDash: year === 2025 ? [5, 4] : [], tension: .25, spanGaps: false, yAxisID: 'yBrick' });
    unitsDatasets.push({ label: `.com piezas${suffix}`, data: labels.map((_, i) => trendValue(records, year, i + 1, 'units_com')), borderColor: year === 2025 ? TREND_COLORS.com2025 : TREND_COLORS.com, borderDash: year === 2025 ? [5, 4] : [], tension: .25, spanGaps: false, yAxisID: 'yUnits' });
    unitsDatasets.push({ label: `Brick/Piso piezas${suffix}`, data: labels.map((_, i) => trendValue(records, year, i + 1, 'units_piso')), borderColor: year === 2025 ? TREND_COLORS.piso2025 : TREND_COLORS.piso, borderDash: year === 2025 ? [5, 4] : [], tension: .25, spanGaps: false, yAxisID: 'yUnits' });
  });
  const growthYear = selected === '2025' ? 2025 : 2026;
  salesDatasets.push({ type: 'bar', label: `Crec. .com vs LY${growthYear === 2025 ? ' (N/D)' : ''}`, data: labels.map((_, i) => trendGrowth(records, growthYear, i + 1, 'com')), backgroundColor: '#0053e288', yAxisID: 'yGrowth', order: 2 });
  salesDatasets.push({ type: 'bar', label: `Crec. Brick/Piso vs LY${growthYear === 2025 ? ' (N/D)' : ''}`, data: labels.map((_, i) => trendGrowth(records, growthYear, i + 1, 'piso')), backgroundColor: '#b7790088', yAxisID: 'yGrowth', order: 2 });

  monthlyTrendChart = new Chart(document.getElementById('monthlyTrendChart'), { type: 'line', data: { labels, datasets: salesDatasets }, options: trendChartOptions('Ventas $ y crecimiento mensual vs LY', { yCom: { position: 'left', beginAtZero: true, title: { display: true, text: 'Ventas .com $' }, grid: { drawOnChartArea: false } }, yBrick: { position: 'right', beginAtZero: true, title: { display: true, text: 'Ventas Brick/Piso $' }, grid: { drawOnChartArea: false } }, yGrowth: { position: 'right', offset: true, beginAtZero: false, title: { display: true, text: 'Crecimiento vs LY' }, ticks: { callback: v => `${(v * 100).toFixed(0)}%` }, grid: { drawOnChartArea: false } } }) });
  monthlyTrendUnitsChart = new Chart(document.getElementById('monthlyTrendUnitsChart'), { type: 'line', data: { labels, datasets: unitsDatasets }, options: trendChartOptions('Piezas vendidas por canal', { yUnits: { position: 'left', beginAtZero: true, title: { display: true, text: 'Piezas' } } }) });
}

const monthlyTrendYearSelect = document.getElementById('monthlyTrendYear');
if (monthlyTrendYearSelect) monthlyTrendYearSelect.addEventListener('change', event => { monthlyTrendYear = event.target.value; renderMonthlyTrend(); });

let summaryOpen = new Set();
function renderCategorySummary(rows) {
  const idx = expColIdx, groups = new Map();
  rows.forEach(r => { const k = r[idx.Cat_Desc] || 'Sin categoría'; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(r); });
  const metric = (g, c) => sumOrNull(g.map(r => r[idx[c]]));
  const growth = (g, ty, ly) => exactGrowth([metric(g, ty)], [metric(g, ly)]);
  const marginPct = g => { const margin = metric(g, 'Margen_Sostenido_Retail_MTD'), cost = metric(g, 'Margen_Inicial_Costo_MTD'); return margin == null || cost == null || margin + cost === 0 ? null : margin / (margin + cost); };
  const cells = g => `<td class="px-2 py-1 text-right">${fmtPesos(metric(g, 'Margen_Sostenido_Retail_MTD'))}</td><td class="px-2 py-1 text-right">${badge(marginPct(g))}</td><td class="px-2 py-1 text-right">${Math.round(metric(g, 'Inv_Pzas_Total') || 0).toLocaleString('es-MX')}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(g, 'Inv_MXN_Total'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(g, 'Com_Pesos_MTD'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(g, 'Piso_Pesos_MTD'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(g, 'Com_Pesos_YTD'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(g, 'Piso_Pesos_YTD'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(g, 'Com_Pesos_L7D'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(g, 'Piso_Pesos_L7D'))}</td><td>${badge(growth(g, 'Com_Pesos_MTD', 'Com_Pesos_MTDLY'))}</td><td>${badge(growth(g, 'Piso_Pesos_MTD', 'Piso_Pesos_MTDLY'))}</td><td>${badge(growth(g, 'Com_Pesos_YTD', 'Com_Pesos_YTDLY'))}</td><td>${badge(growth(g, 'Piso_Pesos_YTD', 'Piso_Pesos_YTDLY'))}</td><td>${badge(growth(g, 'Com_Pesos_L7D', 'Com_Pesos_L7DLY'))}</td><td>${badge(growth(g, 'Piso_Pesos_L7D', 'Piso_Pesos_L7DLY'))}</td>`;
  const sub = g => { const m = new Map(); g.forEach(r => { const k = r[idx.Sub_Cat_Desc] || 'Sin subcategoría'; if (!m.has(k)) m.set(k, []); m.get(k).push(r); }); return `<table class="w-full text-xs"><thead><tr><th>Subcategoría</th><th>Items</th><th>Margen sost. MTD $</th><th>% margen</th><th>MTD .com</th><th>MTD Brick</th><th>% cr .com</th><th>% cr Brick</th><th>YTD .com</th><th>YTD Brick</th><th>L7D .com</th><th>L7D Brick</th></tr></thead><tbody>${[...m].map(([k,x]) => `<tr><td class="px-2 py-1 font-semibold">${k}</td><td>${x.length}</td><td>${fmtPesos(metric(x,'Margen_Sostenido_Retail_MTD'))}</td><td>${badge(marginPct(x))}</td><td>${fmtPesos(metric(x,'Com_Pesos_MTD'))}</td><td>${fmtPesos(metric(x,'Piso_Pesos_MTD'))}</td><td>${badge(growth(x,'Com_Pesos_MTD','Com_Pesos_MTDLY'))}</td><td>${badge(growth(x,'Piso_Pesos_MTD','Piso_Pesos_MTDLY'))}</td><td>${fmtPesos(metric(x,'Com_Pesos_YTD'))}</td><td>${fmtPesos(metric(x,'Piso_Pesos_YTD'))}</td><td>${fmtPesos(metric(x,'Com_Pesos_L7D'))}</td><td>${fmtPesos(metric(x,'Piso_Pesos_L7D'))}</td></tr>`).join('')}</tbody></table>`; };
  const entries = [...groups].sort((a,b) => b[1].length - a[1].length);
  document.getElementById('categorySummaryBody').innerHTML = entries.map(([name,g],i) => `<tr class="border-b cursor-pointer hover:bg-blue-50" onclick="toggleSummary(${i})"><td class="px-2 py-1 font-semibold">${summaryOpen.has(i) ? '▾' : '▸'} ${name}</td><td class="px-2 py-1 text-right">${g.length.toLocaleString('es-MX')}</td>${cells(g)}</tr><tr class="${summaryOpen.has(i) ? '' : 'hidden'}"><td colspan="18" class="p-2 bg-gray-50">${sub(g)}</td></tr>`).join('');
  document.getElementById('categorySummaryFoot').innerHTML = `<tr class="totals-row"><td class="px-2 py-1">TOTAL</td><td class="px-2 py-1 text-right">${rows.length.toLocaleString('es-MX')}</td>${cells(rows)}</tr>`;
}
function toggleSummary(i) { summaryOpen.has(i) ? summaryOpen.delete(i) : summaryOpen.add(i); expRender(); }

function expRender() {
  expBuildHead();
  let rows = expFilteredRows();
  document.getElementById('explorerCount').textContent = `${rows.length.toLocaleString('es-MX')} items encontrados (de ${DATA2.rows.length.toLocaleString('es-MX')} totales)`;
  rows = expSortRows(rows);

  const totalPages = Math.max(1, Math.ceil(rows.length / expState.pageSize));
  if (expState.page > totalPages) expState.page = totalPages;
  const startIdx = (expState.page - 1) * expState.pageSize;
  const pageRows = rows.slice(startIdx, startIdx + expState.pageSize);

  document.getElementById('explorerBody').innerHTML = pageRows.map(r => '<tr>' +
    visibleCols.map((c, i) => {
      const isNumeric = DATA2.numeric_fields.includes(c);
      return `<td class="px-3 py-1.5 ${isNumeric ? 'text-right font-mono' : 'text-left'}">${expFormatCell(c, r[expColIdx[c]])}</td>`;
    }).join('') + '</tr>').join('');

  expBuildTotals(rows);
  renderMonthlyTrend();
  renderCategorySummary(rows);

  if (expState.view === 'suppliers') expRenderSuppliers();

  document.getElementById('explorerPageInfo').textContent = `Página ${expState.page} de ${totalPages}`;
  document.getElementById('explorerPrev').disabled = expState.page <= 1;
  document.getElementById('explorerNext').disabled = expState.page >= totalPages;
}

function expCsvCell(value) {
  if (value == null) return '';
  const text = String(value);
  return /[\";,\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

function expDownloadSupplier(index) {
  const group = supplierDownloadGroups[index];
  if (group) expDownloadRowsCsv(group[1], `proveedor_${String(group[0]).replace(/[^a-z0-9]+/gi, '_').slice(0, 60)}`);
}

function expDownloadAllSuppliers() {
  supplierDownloadGroups.forEach(([, rows]) => expDownloadRowsCsv(rows, 'proveedor'));
}

function expDownloadCsv() {
  expDownloadRowsCsv(expFilteredRows(), 'explorador_bq_filtrado');
}

function expDownloadAllCsv() {
  expDownloadRowsCsv(DATA2.rows, 'explorador_bq_completo');
}

function expDownloadRowsCsv(sourceRows, filePrefix) {
  const rows = expSortRows(sourceRows);
  const header = visibleCols.map(c => expCsvCell(expLabel(c)));
  const body = rows.map(row => visibleCols.map(c => expCsvCell(row[expColIdx[c]])).join(','));
  const csv = '\uFEFF' + [header.join(','), ...body].join('\r\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${filePrefix}_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

document.getElementById('explorerDownloadCsv').addEventListener('click', expDownloadCsv);
document.getElementById('supplierDownloadAll').addEventListener('click', expDownloadAllSuppliers);
document.getElementById('explorerDownloadAllCsv').addEventListener('click', expDownloadAllCsv);


document.getElementById('explorerPageSize').addEventListener('change', e => {
  expState.pageSize = parseInt(e.target.value, 10);
  expState.page = 1;
  expRender();
});
document.getElementById('explorerPrev').addEventListener('click', () => { expState.page--; expRender(); });
document.getElementById('explorerNext').addEventListener('click', () => { expState.page++; expRender(); });
document.getElementById('explorerReset').addEventListener('click', () => {
  DATA2.filter_fields.forEach(f => { expState.filters[f] = new Set(); });
  expState.search = '';
  expState.page = 1;
  expBuildFilters();
  document.getElementById('explorerSearch').value = '';
  expRender();
});

expBuildFilters();
expRender();
