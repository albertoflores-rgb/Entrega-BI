# -*- coding: utf-8 -*-
"""Mini-app FastAPI -- v2 -- Historico DIARIO (fuente migrada 07-sep-2026,
ver db.py) 2025 completo + YTD 2026, compartida entre TODO el negocio
(6 equipos E-Catman + Abarrotes + 5 categorias huerfanas -- 76 en
total, selector de area en el dropdown, un solo servidor -- no N apps
separadas). Incluye tabla de metricas (precio/costo/margen/CR YoY/MoM/
share .com-piso) por mes, MAS Margen Inicial/Sostenido (Netships+MUMD,
agregado 08-sep-2026, cobertura ampliada a 73/76 categorias 10-sep-2026).

OJO: esta es la v2, vive en su PROPIA carpeta (historico_app_v2) para
no pisar la v1 (historico_app, grano mensual, sin Margen Inicial/
Sostenido) -- convencion de este repo para cambios grandes (mismo
patron que las series de queries 'Adobe Impresiones Item'). Puerto
distinto (8422 vs 8421 de la v1) para poder correr ambas al mismo
tiempo sin choque.

Correr:
    .venv\\Scripts\\python.exe -m uvicorn app:app --reload --port 8422
Luego abrir http://127.0.0.1:8422
"""
from __future__ import annotations
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import db

APP_DIR = Path(__file__).parent
app = FastAPI(title="[v2] Historico Diario 2025+2026 -- Todo el Negocio E-Catman (Margen Inicial/Sostenido)")


@app.get("/", response_class=HTMLResponse)
def index():
    return (APP_DIR / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/teams")
def teams():
    return db.get_teams()


@app.get("/api/meta")
def meta():
    return {"n_months_2026": db.n_months_2026()}


@app.get("/api/entities")
def entities(team: str, level: str, cat_filter: int | None = None,
             subcat_filter: int | None = None, search: str | None = None):
    return db.get_entities(team, level, cat_filter, subcat_filter, search)


@app.get("/api/worst_items")
def worst_items(team: str, cat_filter: int | None = None,
                subcat_filter: int | None = None, limit: int = 20):
    return db.get_worst_items(team, cat_filter, subcat_filter, limit)


@app.get("/api/squad_series")
def squad_series(metric: str = "pesos", canal: str = "total"):
    return db.get_squad_series(metric, canal)


@app.get("/api/total_series")
def total_series(metric: str = "pesos", canal: str = "total"):
    return db.get_total_series(metric, canal)


@app.get("/api/series")
def series(team: str, level: str, keys: str, metric: str = "pesos", canal: str = "total"):
    key_list = [k for k in keys.split(",") if k]
    return db.get_series(team, level, key_list, metric, canal)


@app.get("/api/metrics_table")
def metrics_table(team: str, level: str, keys: str):
    """Tabla de metricas mensuales (precio/costo/margen/CR YoY/MoM/share
    .com-piso) con YTD 2026 + LY 2025 completo lado a lado. Grano: el
    mismo nivel elegido (categoria/subcategoria/item), agregando todos
    los clubs -- ver db.get_metrics_table()."""
    key_list = [k for k in keys.split(",") if k]
    return db.get_metrics_table(team, level, key_list)


app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")
