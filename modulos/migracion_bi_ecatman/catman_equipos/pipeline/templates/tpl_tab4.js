// TAB 4: Promociones Vigentes -- datos reales de DATA2.price_history.
const promoState = { rows: [], filtered: [] };
const promoSalesByItem = new Map();
const promoText = value => String(value ?? '').trim();
const promoMoney = value => value == null ? '-' : `$${Number(value).toLocaleString('es-MX', {maximumFractionDigits: 2})}`;
const promoPct = value => value == null ? '-' : `${(Number(value) * 100).toFixed(1)}%`;

function promoOptions(id, values) {
  const select = document.getElementById(id);
  [...new Set(values.map(promoText).filter(Boolean))].sort((a,b) => a.localeCompare(b, 'es')).forEach(value => {
    const option = document.createElement('option'); option.value = value; option.textContent = value; select.appendChild(option);
  });
}
function renderPromoRows() {
  const provider = document.getElementById('promoProviderFilter').value.toLowerCase();
  const status = document.getElementById('promoStatusFilter').value.toLowerCase();
  const promo = document.getElementById('promoNameFilter').value.trim().toLowerCase();
  const item = document.getElementById('promoItemFilter').value.trim().toLowerCase();
  const home = document.getElementById('promoHomeFilter').value.toLowerCase();
  const art = document.getElementById('promoArtFilter').value.toLowerCase();
  promoState.filtered = promoState.rows.filter(row => {
    const providerText = promoText(row.Proveedor).toLowerCase();
    const statusText = promoText(row.Status).toLowerCase();
    const promoTextValue = promoText(row.Promo).toLowerCase();
    const itemText = `${row.Item_Nbr} ${promoText(row.Item_Desc)}`.toLowerCase();
    const homeText = promoText(row.Visibilidad_Home).toLowerCase();
    const artText = promoText(row.Arte_Carrusel).toLowerCase();
    return (!provider || providerText === provider) && (!status || statusText === status) && (!promo || promoTextValue.includes(promo)) && (!item || itemText.includes(item)) && (!home || homeText === home) && (!art || artText === art);
  });
  document.getElementById('promoCount').textContent = `${promoState.filtered.length.toLocaleString('es-MX')} filas encontradas`;
  document.getElementById('promoBody').innerHTML = promoState.filtered.slice(0, 5000).map(row => { const sales = promoSalesByItem.get(String(row.Item_Nbr)) || {}; return `<tr class="border-b border-gray-100 hover:bg-green-50">
    <td class="px-3 py-1.5 font-mono">${row.Item_Nbr ?? '-'}</td><td class="px-3 py-1.5">${promoText(row.Item_Desc) || '-'}</td><td class="px-3 py-1.5">${promoText(row.Proveedor) || '-'}</td>
    <td class="px-3 py-1.5 text-right font-mono">${promoMoney(row.Precio_Regular)}</td><td class="px-3 py-1.5 text-right font-mono">${promoMoney(row.Precio_Especial)}</td><td class="px-3 py-1.5 text-right font-mono">${promoMoney(row.Ahorro)}</td><td class="px-3 py-1.5 text-right">${promoPct(row.Ahorro_Pct)}</td>
    <td class="px-3 py-1.5">${promoText(row.Promo) || '-'}</td><td class="px-3 py-1.5">${promoText(row.Inicio) || '-'} → ${promoText(row.Fin) || '-'}</td><td class="px-3 py-1.5">${promoText(row.Status) || '-'}</td><td class="px-3 py-1.5">${promoText(row.Visibilidad_Home) || 'N/D'}</td><td class="px-3 py-1.5">${promoText(row.Arte_Carrusel) || 'N/D'}</td><td class="px-3 py-1.5 text-right font-mono">${promoMoney(sales.com_mtd)}</td><td class="px-3 py-1.5 text-right font-mono">${promoMoney(sales.piso_mtd)}</td><td class="px-3 py-1.5 text-right font-mono">${promoMoney(sales.com_ytd)}</td><td class="px-3 py-1.5 text-right font-mono">${promoMoney(sales.piso_ytd)}</td><td class="px-3 py-1.5 text-right font-mono">${promoMoney(sales.com_l7d)}</td><td class="px-3 py-1.5 text-right font-mono">${promoMoney(sales.piso_l7d)}</td><td class="px-3 py-1.5" title="${promoText(row.Visibility_Note)}">${promoText(row.Paginas_Visibilidad) || 'N/D'}${promoText(row.Titulos_Arte_Carrusel) !== 'N/D' ? `<br><span class="text-gray-400">${promoText(row.Titulos_Arte_Carrusel)}</span>` : ''}</td>
  </tr>`; }).join('') || '<tr><td colspan="19" class="px-3 py-6 text-center text-gray-400">Sin filas para los filtros seleccionados.</td></tr>';
}
function initPromoTab() {
  const history = DATA2.price_history || {};
  promoState.rows = history.matched_rows || [];
  const salesCols = DATA2.columns || [];
  const salesIndex = Object.fromEntries(salesCols.map((column, index) => [column, index]));
  (DATA2.rows || []).forEach(itemRow => {
    const item = String(itemRow[salesIndex.Item_Nbr]);
    promoSalesByItem.set(item, {
      com_mtd: itemRow[salesIndex.Com_Pesos_MTD], piso_mtd: itemRow[salesIndex.Piso_Pesos_MTD],
      com_ytd: itemRow[salesIndex.Com_Pesos_YTD], piso_ytd: itemRow[salesIndex.Piso_Pesos_YTD],
      com_l7d: itemRow[salesIndex.Com_Pesos_L7D], piso_l7d: itemRow[salesIndex.Piso_Pesos_L7D],
    });
  });
  document.getElementById('promoUnavailable').style.display = history.available ? 'none' : 'block';
  document.getElementById('promoContent').style.display = history.available ? 'block' : 'none';
  document.getElementById('promoSourceNote').textContent = history.warning ? `${history.warning} Los estados de visibilidad sin captura se muestran como N/D.` : 'Visibilidad cruzada contra snapshot Home/arte; N/D significa que no existe captura para ese item/departamento.';
  if (!history.available) { document.getElementById('promoUnavailable').textContent = history.warning || 'Histórico de precios no disponible.'; return; }
  document.getElementById('promoKpiRows').textContent = promoState.rows.length.toLocaleString('es-MX');
  document.getElementById('promoKpiItems').textContent = new Set(promoState.rows.map(row => row.Item_Nbr)).size.toLocaleString('es-MX');
  document.getElementById('promoKpiActive').textContent = promoState.rows.filter(row => promoText(row.Promo) || row.Precio_Especial != null || row.Ahorro != null).length.toLocaleString('es-MX');
  document.getElementById('promoKpiProviders').textContent = new Set(promoState.rows.map(row => promoText(row.Proveedor)).filter(Boolean)).size.toLocaleString('es-MX');
  document.getElementById('promoKpiFiles').textContent = (history.files || []).length.toLocaleString('es-MX');
  document.getElementById('promoKpiHome').textContent = promoState.rows.filter(row => row.Visibilidad_Home === 'Visible').length.toLocaleString('es-MX');
  promoOptions('promoProviderFilter', promoState.rows.map(row => row.Proveedor));
  promoOptions('promoStatusFilter', promoState.rows.map(row => row.Status));
  promoOptions('promoHomeFilter', promoState.rows.map(row => row.Visibilidad_Home));
  promoOptions('promoArtFilter', promoState.rows.map(row => row.Arte_Carrusel));
  ['promoProviderFilter','promoStatusFilter','promoNameFilter','promoItemFilter','promoHomeFilter','promoArtFilter'].forEach(id => document.getElementById(id).addEventListener('input', renderPromoRows));
  document.getElementById('promoReset').addEventListener('click', () => { ['promoProviderFilter','promoStatusFilter','promoNameFilter','promoItemFilter','promoHomeFilter','promoArtFilter'].forEach(id => document.getElementById(id).value = ''); renderPromoRows(); });
  renderPromoRows();
}
initPromoTab();
