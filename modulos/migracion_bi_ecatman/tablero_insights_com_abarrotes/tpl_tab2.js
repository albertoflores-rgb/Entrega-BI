// ===== TAB 2: Explorador BQ =====
const EXP_LABELS = {
  Item_Nbr: 'Item #', Item_Desc_1: 'Descripción', Cat_Desc: 'Categoría',
  Sub_Cat_Desc: 'Subcategoría', Proveedor: 'Proveedor', Tipo: 'Tipo',
  Costo_Unit: 'Costo Unitario',
  Status: 'Status', Semaforo_OH: 'Inventario', En_Parrilla: 'En Parrilla',
  Promo_Vigente: 'Promo Vigente', Top_L7D_Cat: 'Top L7D (Cat)',
  Inv_Pzas_Total: 'Inv. Pzas Total', Inv_MXN_Total: 'Inv. Valor $',
  Club_con_Inventario: 'Tiendas con Inv.', Precio_Venta: 'Precio',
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
  Piso_Pzas_Q1_2026: 'Piso Q1 2026 (pzas)', Piso_Pesos_Q1_2026: 'Piso Q1 2026 $',
  Com_Pzas_Q1_2026: '.com Q1 2026 (pzas)', Com_Pesos_Q1_2026: '.com Q1 2026 $',
  Piso_Pzas_Q2_2026: 'Piso Q2 2026 (pzas)', Piso_Pesos_Q2_2026: 'Piso Q2 2026 $',
  Com_Pzas_Q2_2026: '.com Q2 2026 (pzas)', Com_Pesos_Q2_2026: '.com Q2 2026 $',
  Piso_Pzas_Q3_2026: 'Piso Q3 2026 (pzas)', Piso_Pesos_Q3_2026: 'Piso Q3 2026 $',
  Com_Pzas_Q3_2026: '.com Q3 2026 (pzas)', Com_Pesos_Q3_2026: '.com Q3 2026 $',
  Piso_Pzas_Q4_2026: 'Piso Q4 2026 (pzas)', Piso_Pesos_Q4_2026: 'Piso Q4 2026 $',
  Com_Pzas_Q4_2026: '.com Q4 2026 (pzas)', Com_Pesos_Q4_2026: '.com Q4 2026 $',
  Piso_Pesos_YTD2YS: 'Piso 2024 (2YS) YTD $', Com_Pesos_YTD2YS: '.com 2024 (2YS) YTD $',
  Crecimiento_Piso_Pesos_YTD2YS: 'Crec Piso 2YS YTD', Crecimiento_Com_Pesos_YTD2YS: 'Crec .com 2YS YTD',
  Piso_Pesos_MTD2YS: 'Piso 2024 (2YS) MTD $', Com_Pesos_MTD2YS: '.com 2024 (2YS) MTD $',
  Crecimiento_Piso_Pesos_MTD2YS: 'Crec Piso 2YS MTD', Crecimiento_Com_Pesos_MTD2YS: 'Crec .com 2YS MTD',
  Piso_Pesos_L7D2YS: 'Piso 2024 (2YS) L7D $', Com_Pesos_L7D2YS: '.com 2024 (2YS) L7D $',
  Crecimiento_Piso_Pesos_L7D2YS: 'Crec Piso 2YS L7D', Crecimiento_Com_Pesos_L7D2YS: 'Crec .com 2YS L7D',
  Diferenciador_Venta_MTD: 'Mejor crecimiento MTD',
  Diferenciador_Venta_L7D: 'Mejor crecimiento L7D',
  Piezas_Orden_Com_MTD: 'Piezas por orden .com MTD',
  Tipo_Socio_Estimado: 'Socio estimado',
  Margen_Inicial_Retail_YTD: 'Margen inicial YTD $', Margen_Inicial_Costo_YTD: 'Costo inicial YTD $', Margen_Inicial_Pct_YTD: 'Margen inicial YTD %', Margen_Sostenido_Retail_YTD: 'Margen sostenido YTD $', Margen_Sostenido_Pct_YTD: 'Margen sostenido YTD %',
  Adobe_Search_YTD: 'Impresiones Search YTD', impressions_search_ytd: 'Impresiones Search YTD', impressions_search_ytd_ly: 'Impresiones Search YTD LY', impressions_search_mtd: 'Impresiones Search MTD', impressions_search_mtd_ly: 'Impresiones Search MTD LY', impressions_search_l7d: 'Impresiones Search L7D', impressions_search_l7d_ly: 'Impresiones Search L7D LY',
  atc_pct_ytd: '% ATC global YTD (TY)', atc_pct_mtd: '% ATC global MTD (TY)', atc_pct_l7d: '% ATC global L7D (TY)', bounce_rate_ytd: 'Bounce global YTD (TY)', bounce_rate_mtd: 'Bounce global MTD (TY)', bounce_rate_l7d: 'Bounce global L7D (TY)',
  Margen_Inicial_Retail_MTD: 'Margen inicial MTD $', Margen_Inicial_Costo_MTD: 'Costo inicial MTD $', Margen_Inicial_Pct_MTD: 'Margen inicial MTD %', Margen_Sostenido_Retail_MTD: 'Margen sostenido MTD $', Margen_Sostenido_Pct_MTD: 'Margen sostenido MTD %',
  Margen_Inicial_Retail_L7D: 'Margen inicial L7D $', Margen_Inicial_Costo_L7D: 'Costo inicial L7D $', Margen_Inicial_Pct_L7D: 'Margen inicial L7D %', Margen_Sostenido_Retail_L7D: 'Margen sostenido L7D $', Margen_Sostenido_Pct_L7D: 'Margen sostenido L7D %',
};
const EXP_PCT_COLS = new Set([
  'Crecimiento_Piso_Pesos_YTD', 'Crecimiento_Com_Pesos_YTD',
  'Crecimiento_Piso_Pesos_MTD', 'Crecimiento_Com_Pesos_MTD',
  'Crecimiento_Piso_Pesos_L7D', 'Crecimiento_Com_Pesos_L7D',
  'Crecimiento_Piso_Pesos_YTD2YS', 'Crecimiento_Com_Pesos_YTD2YS',
  'Crecimiento_Piso_Pesos_MTD2YS', 'Crecimiento_Com_Pesos_MTD2YS',
  'Crecimiento_Piso_Pesos_L7D2YS', 'Crecimiento_Com_Pesos_L7D2YS',
  'Margen_Inicial_Pct_YTD', 'Margen_Sostenido_Pct_YTD', 'Margen_Inicial_Pct_MTD', 'Margen_Sostenido_Pct_MTD', 'Margen_Inicial_Pct_L7D', 'Margen_Sostenido_Pct_L7D',
  'atc_pct_ytd', 'atc_pct_mtd', 'atc_pct_l7d', 'bounce_rate_ytd', 'bounce_rate_mtd', 'bounce_rate_l7d',
]);
const EXP_SHARE_COLS = new Set(['Share_Com_YTD', 'Share_Com_MTD', 'Share_Com_L7D']);
const EXP_MONEY_COLS = new Set([
  'Piso_Pesos_Q1_2026', 'Com_Pesos_Q1_2026', 'Piso_Pesos_Q2_2026', 'Com_Pesos_Q2_2026',
  'Piso_Pesos_Q3_2026', 'Com_Pesos_Q3_2026', 'Piso_Pesos_Q4_2026', 'Com_Pesos_Q4_2026',
  'Margen_Inicial_Retail_YTD', 'Margen_Inicial_Costo_YTD', 'Margen_Sostenido_Retail_YTD', 'Margen_Inicial_Retail_MTD', 'Margen_Inicial_Costo_MTD', 'Margen_Sostenido_Retail_MTD', 'Margen_Inicial_Retail_L7D', 'Margen_Inicial_Costo_L7D', 'Margen_Sostenido_Retail_L7D',

  'Piso_Pesos_YTD', 'Com_Pesos_YTD',
  'Piso_Pesos_MTD', 'Com_Pesos_MTD',
  'Piso_Pesos_L7D', 'Com_Pesos_L7D',
  'Piso_Pesos_YTD2YS', 'Com_Pesos_YTD2YS',
  'Piso_Pesos_MTD2YS', 'Com_Pesos_MTD2YS',
  'Piso_Pesos_L7D', 'Com_Pesos_L7D',
  'Piso_Pesos_YTD2YS', 'Com_Pesos_YTD2YS',
  'Piso_Pesos_MTD2YS', 'Com_Pesos_MTD2YS',
  'Piso_Pesos_L7D2YS', 'Com_Pesos_L7D2YS',
  'Margen_Inicial_Retail_YTD', 'Margen_Inicial_Costo_YTD', 'Margen_Sostenido_Retail_YTD',
  'Margen_Inicial_Retail_MTD', 'Margen_Inicial_Costo_MTD', 'Margen_Sostenido_Retail_MTD',
  'Margen_Inicial_Retail_L7D', 'Margen_Inicial_Costo_L7D', 'Margen_Sostenido_Retail_L7D',
]);
const EXP_BOOL_COLS = new Set(['En_Parrilla', 'Promo_Vigente']);

// Descriptor de como totalizar cada columna en la fila de totales (refleja
// SIEMPRE el conjunto filtrado completo, no solo la pagina visible).
const EXP_TOTALS_TYPE = {
  Inv_Pzas_Total: 'sum_pzas', Inv_MXN_Total: 'sum_money',
  Club_con_Inventario: 'avg_int', Precio_Venta: 'avg_money',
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
  Piso_Pzas_Q1_2026: 'sum_pzas', Piso_Pesos_Q1_2026: 'sum_money', Com_Pzas_Q1_2026: 'sum_pzas', Com_Pesos_Q1_2026: 'sum_money',
  Piso_Pzas_Q2_2026: 'sum_pzas', Piso_Pesos_Q2_2026: 'sum_money', Com_Pzas_Q2_2026: 'sum_pzas', Com_Pesos_Q2_2026: 'sum_money',
  Piso_Pzas_Q3_2026: 'sum_pzas', Piso_Pesos_Q3_2026: 'sum_money', Com_Pzas_Q3_2026: 'sum_pzas', Com_Pesos_Q3_2026: 'sum_money',
  Piso_Pzas_Q4_2026: 'sum_pzas', Piso_Pesos_Q4_2026: 'sum_money', Com_Pzas_Q4_2026: 'sum_pzas', Com_Pesos_Q4_2026: 'sum_money',
  Crecimiento_Piso_Pesos_L7D: 'growth_exact:Piso_Pesos_L7D:Piso_Pesos_L7DLY',
  Crecimiento_Com_Pesos_L7D: 'growth_exact:Com_Pesos_L7D:Com_Pesos_L7DLY',
  Share_Com_L7D: 'share:Com_Pesos_L7D:Piso_Pesos_L7D',
  Crecimiento_Piso_Pesos_YTD2YS: 'growth_exact:Piso_Pesos_YTD:Piso_Pesos_YTD2YS',
  Crecimiento_Com_Pesos_YTD2YS: 'growth_exact:Com_Pesos_YTD:Com_Pesos_YTD2YS',
  Crecimiento_Piso_Pesos_MTD2YS: 'growth_exact:Piso_Pesos_MTD:Piso_Pesos_MTD2YS',
  Crecimiento_Com_Pesos_MTD2YS: 'growth_exact:Com_Pesos_MTD:Com_Pesos_MTD2YS',
  Crecimiento_Piso_Pesos_L7D2YS: 'growth_exact:Piso_Pesos_L7D:Piso_Pesos_L7D2YS',
  Crecimiento_Com_Pesos_L7D2YS: 'growth_exact:Com_Pesos_L7D:Com_Pesos_L7D2YS',
  Piso_Pesos_YTD2YS: 'sum_money', Com_Pesos_YTD2YS: 'sum_money',
  Piso_Pesos_MTD2YS: 'sum_money', Com_Pesos_MTD2YS: 'sum_money',
  Piso_Pesos_L7D2YS: 'sum_money', Com_Pesos_L7D2YS: 'sum_money',
  En_Parrilla: 'count_bool', Promo_Vigente: 'count_bool',
  Margen_Inicial_Retail_YTD: 'sum_money', Margen_Inicial_Costo_YTD: 'sum_money',
  Margen_Sostenido_Retail_YTD: 'sum_money',
  Margen_Inicial_Retail_MTD: 'sum_money', Margen_Inicial_Costo_MTD: 'sum_money',
  Margen_Sostenido_Retail_MTD: 'sum_money',
  Margen_Inicial_Retail_L7D: 'sum_money', Margen_Inicial_Costo_L7D: 'sum_money',
  Margen_Sostenido_Retail_L7D: 'sum_money',
  Margen_Inicial_Pct_YTD: 'margin_pct:Margen_Inicial_Retail_YTD:Margen_Inicial_Costo_YTD',
  Margen_Sostenido_Pct_YTD: 'margin_pct:Margen_Sostenido_Retail_YTD:Margen_Inicial_Costo_YTD',
  Margen_Inicial_Pct_MTD: 'margin_pct:Margen_Inicial_Retail_MTD:Margen_Inicial_Costo_MTD',
  Margen_Sostenido_Pct_MTD: 'margin_pct:Margen_Sostenido_Retail_MTD:Margen_Inicial_Costo_MTD',
  Margen_Inicial_Pct_L7D: 'margin_pct:Margen_Inicial_Retail_L7D:Margen_Inicial_Costo_L7D',
  Margen_Sostenido_Pct_L7D: 'margin_pct:Margen_Sostenido_Retail_L7D:Margen_Inicial_Costo_L7D',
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
    if (type.startsWith('margin_pct:')) {
      const [, marginCol, costCol] = type.split(':');
      const margin = sumOrNull(col(marginCol));
      const cost = sumOrNull(col(costCol));
      const pct = margin == null || cost == null || margin + cost === 0 ? null : margin / (margin + cost);
      return `<td class="px-3 py-1.5 text-right">${badge(pct)}</td>`;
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

const expCols = DATA2.columns;
const expColIdx = Object.fromEntries(expCols.map((c, i) => [c, i]));
const HIDDEN_FIELDS = new Set(DATA2.hidden_fields || []);
const visibleCols = expCols.filter(c => !HIDDEN_FIELDS.has(c));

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
  return SUPPLIER_LABELS[col] || EXP_LABELS[col] || col;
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
  const avg = new Set(['Club_con_Inventario', 'Precio_Venta']).has(col);
  if (EXP_MONEY_COLS.has(col)) return fmtPesos(avg ? avgOrNull(nums) : sumOrNull(nums));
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
  const metricCols = visibleCols.filter(col => SUPPLIER_METRIC_COLS.has(col));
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

// ===== Filtros multi-select (checkboxes) -- agregado 03-sep-2026 a
// peticion de Alberto ("esto para todos"), mismo componente que el
// pipeline compartido de los 6 equipos (ver catman_equipos/pipeline/
// templates/tpl_tab2.js -- este archivo es una copia standalone).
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
    return `<th class="px-3 py-2 ${cls}" onclick="expOnSort('${c}')">${EXP_LABELS[c] || c}${arrow}</th>`;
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

let trendSalesChart;
let trendUnitsChart;

function trendEntityMatches(level, selectedValues, search) {
  const source = DATA5?.levels?.[level];
  if (!source) return [];
  return source.entities.filter(entity => {
    const text = `${entity.key} ${entity.label}`.toUpperCase();
    if (selectedValues?.size) return [...selectedValues].some(value => text.includes(String(value).toUpperCase()));
    return !search || text.includes(search.toUpperCase());
  });
}

function aggregateMonthlyTrend(level, entities) {
  const source = DATA5.levels[level];
  const months = {};
  entities.forEach(entity => {
    const series = source.series[entity.key];
    if (!series) return;
    DATA5.dates.forEach((date, index) => {
      const month = date.slice(0, 7);
      if (!months[month]) months[month] = { com: 0, piso: 0, unitsCom: 0, unitsPiso: 0 };
      months[month].com += Number(series.pesos_com?.[index] || 0);
      months[month].piso += Number(series.pesos_fisico?.[index] || 0);
      months[month].unitsCom += Number(series.pzas_com?.[index] || 0);
      months[month].unitsPiso += Number(series.pzas_fisico?.[index] || 0);
    });
  });
  return Object.entries(months).sort(([a], [b]) => a.localeCompare(b));
}

function renderTrendCharts() {
  if (typeof Chart === 'undefined' || typeof DATA5 === 'undefined') return;
  const catValues = expState.filters.Cat_Desc;
  const subValues = expState.filters.Sub_Cat_Desc;
  const search = expState.search || '';
  const level = search ? 'item' : subValues?.size ? 'subcategoria' : 'categoria';
  const selectedValues = search ? null : (level === 'subcategoria' ? subValues : catValues);
  const entities = trendEntityMatches(level, selectedValues, search);
  const monthly = aggregateMonthlyTrend(level, entities);
  const labels = monthly.map(([month]) => month === '2026-12' ? 'Dic MTD' : month);
  const isDefaultView = !catValues?.size && !subValues?.size && !search;
  const growth = key => monthly.map(([month, value], index) => {
    // Diciembre es un corte MTD. En la vista completa usamos el TY/LY MTD
    // del mismo BQ; nunca lo comparamos contra noviembre ni contra un LY
    // mensual completo.
    if (month === '2026-12') {
      const comparison = DATA5.mtd_comparison?.[key === 'com' ? 'com' : 'piso'];
      return isDefaultView && comparison?.growth != null ? comparison.growth : null;
    }
    if (index === 0) return null;
    const previous = monthly[index - 1][1][key];
    return previous ? (value[key] - previous) / previous : null;
  });
  const label = entities.length ? `${level} · ${entities.length} serie(s)` : 'Sin coincidencias';
  document.getElementById('trendSelectionLabel').textContent = label;
  document.getElementById('trendEmpty').classList.toggle('hidden', entities.length > 0);
  const makeChart = (id, previous, config) => {
    previous?.destroy();
    return new Chart(document.getElementById(id), config);
  };
  const common = { responsive: true, maintainAspectRatio: false, interaction: { mode: 'index', intersect: false }, plugins: { legend: { position: 'bottom' } }, scales: { y: { beginAtZero: true } } };
  trendSalesChart = makeChart('trendSalesChart', trendSalesChart, { type: 'line', data: { labels, datasets: [
    { label: '.com $', data: monthly.map(([, v]) => v.com), borderColor: '#0053e2', backgroundColor: '#0053e222', tension: .25, yAxisID: 'yCom' },
    { label: 'Brick/Piso $', data: monthly.map(([, v]) => v.piso), borderColor: '#ffc220', backgroundColor: '#ffc22022', tension: .25, yAxisID: 'yBrick' },
    { type: 'bar', label: 'Crec. .com', data: growth('com'), backgroundColor: '#0053e288', borderColor: '#0053e2', yAxisID: 'yGrowth', order: 2 },
    { type: 'bar', label: 'Crec. Brick', data: growth('piso'), backgroundColor: '#ffc220aa', borderColor: '#a47b00', yAxisID: 'yGrowth', order: 2 },
  ] }, options: { ...common, scales: { x: common.scales.x, yCom: { beginAtZero: true, position: 'left', title: { display: true, text: '.com $' }, grid: { drawOnChartArea: false } }, yBrick: { beginAtZero: true, position: 'right', title: { display: true, text: 'Brick/Piso $' }, grid: { drawOnChartArea: false } }, yGrowth: { position: 'right', offset: true, title: { display: true, text: 'Crecimiento %' }, ticks: { callback: value => `${(value * 100).toFixed(0)}%` }, grid: { drawOnChartArea: false } } }, plugins: { ...common.plugins, title: { display: true, text: 'Venta mensual TY — Dic MTD vs LY MTD' } } } });
  trendUnitsChart = makeChart('trendUnitsChart', trendUnitsChart, { type: 'line', data: { labels, datasets: [
    { label: '.com piezas', data: monthly.map(([, v]) => v.unitsCom), borderColor: '#2a8703', tension: .25, yAxisID: 'yCom' },
    { label: 'Brick/Piso piezas', data: monthly.map(([, v]) => v.unitsPiso), borderColor: '#8a6d00', tension: .25, yAxisID: 'yBrick' },
    { type: 'bar', label: 'Crec. .com piezas', data: growth('unitsCom'), backgroundColor: '#2a870388', borderColor: '#2a8703', yAxisID: 'yGrowth', order: 2 },
    { type: 'bar', label: 'Crec. Brick piezas', data: growth('unitsPiso'), backgroundColor: '#8a6d0088', borderColor: '#8a6d00', yAxisID: 'yGrowth', order: 2 },
  ] }, options: { ...common, scales: { x: common.scales.x, yCom: { beginAtZero: true, position: 'left', title: { display: true, text: '.com piezas' }, grid: { drawOnChartArea: false } }, yBrick: { beginAtZero: true, position: 'right', title: { display: true, text: 'Brick/Piso piezas' }, grid: { drawOnChartArea: false } }, yGrowth: { position: 'right', offset: true, title: { display: true, text: 'Crecimiento %' }, ticks: { callback: value => `${(value * 100).toFixed(0)}%` }, grid: { drawOnChartArea: false } } }, plugins: { ...common.plugins, title: { display: true, text: 'Piezas mensuales TY — Dic MTD' } } } });
}

let summaryGroups = [];
function renderCategorySummary(rows) {
  const groups = new Map();
  rows.forEach(row => {
    const category = row[expColIdx.Cat_Desc] || 'Sin categoría';
    if (!groups.has(category)) groups.set(category, []);
    groups.get(category).push(row);
  });
  summaryGroups = [...groups.entries()].sort((a, b) => b[1].length - a[1].length);
  const metric = (group, column) => sumOrNull(group.map(row => row[expColIdx[column]]));
  const growth = (group, ty, ly) => exactGrowth([metric(group, ty)], [metric(group, ly)]);
  const marginPct = group => {
    const margin = metric(group, 'Margen_Sostenido_Retail_MTD');
    const cost = metric(group, 'Margen_Inicial_Costo_MTD');
    return margin == null || cost == null || margin + cost === 0 ? null : margin / (margin + cost);
  };
  const cells = group => `<td class="px-3 py-1.5 text-right font-mono">${fmtPesos(metric(group, 'Margen_Sostenido_Retail_MTD'))}</td><td class="px-3 py-1.5 text-right">${badge(marginPct(group))}</td><td class="px-3 py-1.5 text-right">${Math.round(metric(group, 'Inv_Pzas_Total') || 0).toLocaleString('es-MX')}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(metric(group, 'Inv_MXN_Total'))}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(metric(group, 'Com_Pesos_MTD'))}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(metric(group, 'Piso_Pesos_MTD'))}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(metric(group, 'Com_Pesos_YTD'))}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(metric(group, 'Piso_Pesos_YTD'))}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(metric(group, 'Com_Pesos_L7D'))}</td><td class="px-3 py-1.5 text-right font-mono">${fmtPesos(metric(group, 'Piso_Pesos_L7D'))}</td><td class="px-3 py-1.5 text-right">${badge(growth(group, 'Com_Pesos_MTD', 'Com_Pesos_MTDLY'))}</td><td class="px-3 py-1.5 text-right">${badge(growth(group, 'Piso_Pesos_MTD', 'Piso_Pesos_MTDLY'))}</td><td class="px-3 py-1.5 text-right">${badge(growth(group, 'Com_Pesos_YTD', 'Com_Pesos_YTDLY'))}</td><td class="px-3 py-1.5 text-right">${badge(growth(group, 'Piso_Pesos_YTD', 'Piso_Pesos_YTDLY'))}</td><td class="px-3 py-1.5 text-right">${badge(growth(group, 'Com_Pesos_L7D', 'Com_Pesos_L7DLY'))}</td><td class="px-3 py-1.5 text-right">${badge(growth(group, 'Piso_Pesos_L7D', 'Piso_Pesos_L7DLY'))}</td>`;
  document.getElementById('categorySummaryBody').innerHTML = summaryGroups.map(([category, group], index) => `<tr class="border-b border-gray-100 cursor-pointer hover:bg-blue-50" onclick="toggleCategorySubcategories(${index})"><td class="px-3 py-1.5 font-semibold">▸ ${category}</td><td class="px-3 py-1.5 text-right">${group.length.toLocaleString('es-MX')}</td>${cells(group)}</tr><tr id="summaryDetail_${index}" class="hidden"><td colspan="18" class="p-3 bg-gray-50">${categorySubcategoryHtml(group)}</td></tr>`).join('');
  document.getElementById('categorySummaryFoot').innerHTML = `<tr class="totals-row"><td class="px-3 py-1.5">TOTAL</td><td class="px-3 py-1.5 text-right">${rows.length.toLocaleString('es-MX')}</td>${cells(rows)}</tr>`;
}
function categorySubcategoryHtml(group) {
  const groups = new Map();
  group.forEach(row => { const key = row[expColIdx.Sub_Cat_Desc] || 'Sin subcategoría'; if (!groups.has(key)) groups.set(key, []); groups.get(key).push(row); });
  const metric = (items, column) => sumOrNull(items.map(row => row[expColIdx[column]]));
  const growth = (items, ty, ly) => exactGrowth([metric(items, ty)], [metric(items, ly)]);
  return `<table class="w-full text-xs"><thead><tr><th class="px-2 py-1 text-left">Subcategoría</th><th class="px-2 py-1 text-right">Items</th><th class="px-2 py-1 text-right">MTD .com</th><th class="px-2 py-1 text-right">MTD Brick</th><th class="px-2 py-1 text-right">% cr .com</th><th class="px-2 py-1 text-right">% cr Brick</th><th class="px-2 py-1 text-right">YTD .com</th><th class="px-2 py-1 text-right">YTD Brick</th><th class="px-2 py-1 text-right">L7D .com</th><th class="px-2 py-1 text-right">L7D Brick</th></tr></thead><tbody>${[...groups.entries()].map(([name, items]) => `<tr><td class="px-2 py-1 font-semibold">${name}</td><td class="px-2 py-1 text-right">${items.length}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(items, 'Com_Pesos_MTD'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(items, 'Piso_Pesos_MTD'))}</td><td class="px-2 py-1 text-right">${badge(growth(items, 'Com_Pesos_MTD', 'Com_Pesos_MTDLY'))}</td><td class="px-2 py-1 text-right">${badge(growth(items, 'Piso_Pesos_MTD', 'Piso_Pesos_MTDLY'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(items, 'Com_Pesos_YTD'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(items, 'Piso_Pesos_YTD'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(items, 'Com_Pesos_L7D'))}</td><td class="px-2 py-1 text-right">${fmtPesos(metric(items, 'Piso_Pesos_L7D'))}</td></tr>`).join('')}</tbody></table>`;
}
function toggleCategorySubcategories(index) {
  document.getElementById(`summaryDetail_${index}`).classList.toggle('hidden');
}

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
  renderTrendCharts();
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
  const header = visibleCols.map(c => expCsvCell(EXP_LABELS[c] || c));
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
