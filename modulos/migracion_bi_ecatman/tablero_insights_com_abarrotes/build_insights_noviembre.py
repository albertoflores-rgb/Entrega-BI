"""Genera el brief ejecutivo de ejecución de venta para noviembre 2026."""
from __future__ import annotations

import html
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OCT_DATA = ROOT / "oct_data.json"
DIGITAL = ROOT / "draft_digital_metrics.html"
OUTPUT = ROOT / "insights_ejecucion_noviembre_2026.html"


def money(value: float) -> str:
    return f"${value / 1_000_000:,.1f}M"


def pct(value: float | None) -> str:
    return "n/d" if value is None else f"{value * 100:.1f}%"


def load_digital() -> list[dict]:
    source = DIGITAL.read_text(encoding="utf-8")
    payload = source.split("const DATA=", 1)[1]
    data, _ = json.JSONDecoder().raw_decode(payload)
    return data


def digital_summary(data: list[dict]) -> dict:
    tm = [item["metrics"].get("tm", {}) for item in data]
    sums = {key: sum(float(row.get(key, 0) or 0) for row in tm)
            for key in ("views", "in_stock_views", "oos_views", "searches", "engagement")}
    exposure = Counter(item.get("exposure", "Ninguno") for item in data)
    categories = defaultdict(lambda: {"items": 0, "views": 0, "searches": 0, "oos": 0})
    for item, row in zip(data, tm):
        bucket = categories[item.get("category", "Sin categoría")]
        bucket["items"] += 1
        bucket["views"] += float(row.get("views", 0) or 0)
        bucket["searches"] += float(row.get("searches", 0) or 0)
        bucket["oos"] += float(row.get("oos_views", 0) or 0)
    sums["oos_rate"] = sums["oos_views"] / sums["views"] if sums["views"] else 0
    sums["in_stock_rate"] = sums["in_stock_views"] / sums["views"] if sums["views"] else 0
    sums["items"] = len(data)
    sums["exposed_items"] = len(data) - exposure.get("Ninguno", 0)
    sums["categories"] = sorted(categories.items(), key=lambda x: x[1]["views"], reverse=True)
    return sums


def card(title: str, value: str, note: str) -> str:
    return f'<div class="card"><div class="label">{title}</div><div class="value">{value}</div><div class="note">{note}</div></div>'


def main() -> None:
    data = json.loads(OCT_DATA.read_text(encoding="utf-8"))
    scope = data["todos"]
    kpi = scope["kpis"]
    october_actual = 460_500_000.0  # One Pager Octubre 2026
    meta_vs_october = kpi["fcst_total"] / october_actual - 1
    trend_vs_october = kpi["trend_total"] / october_actual - 1
    digital = digital_summary(load_digital())
    cats = scope["categorias"]
    items = scope["items"]

    cards = "".join([
        card("FCST noviembre", money(kpi["fcst_total"]), f"vs Nov-25 {money(kpi['ly_total'])}"),
        card("FCST vs Oct-26", pct(meta_vs_october), f"Oct-26: {money(october_actual)}"),
        card("FCST vs Nov-25", pct(kpi["growth_needed_total"]), "crecimiento requerido"),
        card("Tendencia vs Oct-26", pct(trend_vs_october), f"estimado: {money(kpi['trend_total'])}"),
        card("MTD vs Nov-25", pct(kpi["crec_mtd_actual_total"]), "ritmo observado en tablero"),
        card("L7D vs Nov-25", pct(kpi["crec_l7d_actual_total"]), "señal de corto plazo"),
    ])

    cat_rows = "".join(
        f"<tr><td>{html.escape(c['cat_desc'])}</td><td>{money(c['fcst_nov'])}</td>"
        f"<td>{pct(c['growth_needed'])}</td><td>{pct(c['crec_mtd_actual'])}</td>"
        f"<td>{pct(c['crec_l7d_actual'])}</td><td>{money(c['gap'])}</td>"
        f"<td><span class='pill {str(c.get('risk','')).lower()}'>{html.escape(str(c.get('risk','n/d')))}</span></td></tr>"
        for c in cats
    )

    action_rows = []
    for label, rows in (("Apagar incendio", items["apagar_incendios"]),
                        ("Doblar apuesta", items["doblar_apuesta"]),
                        ("Blanco total", items["blanco_total"])):
        for row in rows[:8]:
            action_rows.append(
                f"<tr><td>{label}</td><td>{html.escape(row['item_desc'])}</td>"
                f"<td>{html.escape(row['cat_desc'])}</td><td>{pct(row.get('crec_com_mtd'))}</td>"
                f"<td>{pct(row.get('crec_com_l7d'))}</td><td>{pct(row.get('share_com_mtd'))}</td>"
                f"<td>{'Sí' if row.get('promo_vigente') else 'No'}</td></tr>"
            )

    digital_cats = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{values['items']:,}</td><td>{values['views']:,.0f}</td>"
        f"<td>{values['searches']:,.0f}</td><td>{values['oos']:,.0f}</td></tr>"
        for name, values in digital["categories"]
    )
    html_doc = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Insights ejecución noviembre 2026</title>
<style>body{{font-family:Arial,sans-serif;background:#f5f7fb;color:#172033;margin:0}}main{{max-width:1400px;margin:auto;padding:32px}}h1{{margin-bottom:4px}}h2{{margin-top:32px;border-bottom:2px solid #dbe3f0;padding-bottom:8px}}.muted,.note{{color:#667085}}.grid{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}.card{{background:#fff;border:1px solid #e3e8f0;border-radius:12px;padding:16px;box-shadow:0 2px 5px #1720330d}}.label{{font-size:12px;color:#667085}}.value{{font-size:25px;font-weight:700;margin:8px 0}}.note{{font-size:12px}}table{{width:100%;border-collapse:collapse;background:#fff;font-size:13px}}th,td{{padding:9px;border-bottom:1px solid #e8edf3;text-align:left}}th{{background:#eef3f9}}.pill{{font-weight:700;padding:3px 7px;border-radius:10px;background:#e7f6ec;color:#147a3d}}.pill.riesgo,.pill.alto{{background:#fff0ed;color:#b42318}}.insight{{background:#fff;border-left:4px solid #1d4ed8;padding:13px 16px;margin:10px 0;border-radius:5px}}.callout{{background:#eef6ff;padding:16px;border-radius:10px}}@media(max-width:900px){{.grid{{grid-template-columns:repeat(2,1fr)}}main{{padding:16px}}}}</style></head><body><main>
<h1>Insights de ejecución de venta · Noviembre 2026</h1><p class="muted">Abarrotes .com · fuente: tablero oficial de Insights · corte generado {html.escape(data['generated_at'])}</p>
<div class="grid">{cards}</div>
<h2>Lectura ejecutiva</h2>
<div class="insight"><b>1. La comparación correcta requiere dos bases.</b> El FCST de noviembre ({money(kpi['fcst_total'])}) implica {pct(meta_vs_october)} contra octubre 2026 ({money(october_actual)}) y {pct(kpi['growth_needed_total'])} contra noviembre 2025 ({money(kpi['ly_total'])}). No se debe presentar el FCST como venta real.</div>
<div class="insight"><b>2. El ritmo actual todavía no equivale al cierre.</b> La tendencia estimada es {money(kpi['trend_total'])}, equivalente a {pct(trend_vs_october)} contra octubre 2026 y {pct(kpi['trend_total']/kpi['ly_total']-1)} contra noviembre 2025; queda una brecha de {money(abs(kpi['gap_total']))} contra FCST. La prioridad es cerrar esa brecha con disponibilidad y ejecución en las fechas críticas.</div>
<div class="insight"><b>3. La brecha está concentrada, no distribuida.</b> Ejecutar por categoría y subcategoría: usar la tabla de abajo para asignar dueño, meta diaria y recuperación del gap, en vez de empujar el promedio total.</div>
<div class="insight"><b>4. Journey digital + KW revela demanda que aún no se convierte.</b> El corte tiene {digital['items']:,} items, {digital['views']:,.0f} vistas TM y {digital['searches']:,.0f} búsquedas asociadas. {digital['oos_rate']*100:.1f}% de las vistas TM fueron OOS; además, sólo {digital['exposed_items']:,} items tienen exposición identificada en carruseles. Hay una palanca combinada de disponibilidad + relevancia de KW + exposición.</div>
<div class="insight"><b>5. El plan de acción sale del tablero, no de intuición.</b> Hay {len(items['apagar_incendios'])} items para apagar incendio, {len(items['doblar_apuesta'])} para doblar apuesta y {len(items['blanco_total'])} blancos con demanda física pero sin promo. Activar exposición sólo después de validar inventario.</div>
<h2>Alcance a FCST por categoría</h2><table><thead><tr><th>Categoría</th><th>FCST Nov</th><th>Crec. requerido</th><th>MTD real</th><th>L7D real</th><th>Gap estimado</th><th>Riesgo</th></tr></thead><tbody>{cat_rows}</tbody></table>
<h2>Journey digital + KW</h2><div class="callout"><b>Cómo leerlo:</b> KW asociadas a producto se cruzan con búsquedas internas, mientras la exposición indica presencia en Home/LP. No es correcto convertir búsquedas directamente en venta: son señal de demanda y deben cruzarse con disponibilidad, ATC y conversión.</div>
<div class="grid" style="grid-template-columns:repeat(4,1fr);margin-top:14px">{card('Items analizados',f"{digital['items']:,}",'inventario oficial cruzado')}{card('Vistas TM',f"{digital['views']:,.0f}",'Product Views')}{card('Búsquedas TM',f"{digital['searches']:,.0f}",'KW / internal search')}{card('Vistas OOS',f"{digital['oos_views']:,.0f}",f"{digital['oos_rate']*100:.1f}% de vistas")}</div>
<table style="margin-top:14px"><thead><tr><th>Categoría</th><th>Items</th><th>Vistas TM</th><th>Búsquedas TM</th><th>Vistas OOS</th></tr></thead><tbody>{digital_cats}</tbody></table>
<h2>Accionables de noviembre</h2><table><thead><tr><th>Tipo</th><th>Item</th><th>Categoría</th><th>Crec. MTD</th><th>Crec. L7D</th><th>Share .com</th><th>Promo</th></tr></thead><tbody>{''.join(action_rows)}</tbody></table>
<h2>Cadencia recomendada</h2><ol><li><b>Diario:</b> venta vs FCST, disponibilidad, OOS y L7D de los accionables.</li><li><b>Dos veces por semana:</b> KW con demanda, cobertura de exposición y ATC/conversión.</li><li><b>Semanal:</b> recalcular alcance a FCST por categoría; escalar sólo items con inventario sano.</li><li><b>Cierre:</b> separar efecto de promo, exposición, búsqueda y disponibilidad para no atribuir todo a una sola palanca.</li></ol>
<p class="muted">Nota metodológica: MTD/L7D/YTD y FCST provienen del tablero oficial. Journey digital + KW usa el corte Adobe integrado y el cruce de inventario/carruseles disponible en el mismo tablero. Las búsquedas son proxy de intención, no GMV.</p></main></body></html>'''
    OUTPUT.write_text(html_doc, encoding="utf-8")
    print(f"Generado: {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
