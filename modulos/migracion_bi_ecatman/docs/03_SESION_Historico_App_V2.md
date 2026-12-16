# Sesión BI 03 — Mini-app Histórico V2

## 1. Propósito

Entregar una mini-app interactiva de histórico diario para todo el negocio,
con filtros por categoría, subcategoría, ítem y tienda-ítem; tabla de datos;
simulador de elasticidad; recuperación de utilidad; proyección del resto del
año; y descarga CSV de ejercicios.

**Código:** `Tableros-E-Catman-s/Pipeline_Compartido_Equipos/historico_app_v2/`
**App:** FastAPI + DuckDB, puerto `8422`
**Snapshot:** `historico_diario_combined.parquet`
**Refresh:** `refresh_and_package.py`
**Scheduler:** `MiniAppV2RefreshViernes10AM`

V2 vive separada de `historico_app` V1: V1 es mensual y no tiene margen
inicial/sostenido; V2 es diaria y conserva el histórico anterior sin pisarlo.

## 2. Flujo semanal

1. `pull_data.py` obtiene la base diaria para 76 categorías y la escribe en un
   parquet temporal.
2. `pull_margen_todos_deptos.py` obtiene margen inicial/sostenido para el mismo
   universo y lo deja en CSV temporal/archivo histórico.
3. `_merge_margen.py` une margen con la base sin cambiar el número de filas.
4. Guardrails validan cobertura mínima de categorías y cantidad de filas.
5. Se respalda el parquet vivo y se reemplaza de forma atómica.
6. `package_zip.py` reconstruye el paquete compartible.
7. La app lee localmente DuckDB/Parquet; no ejecuta una consulta BQ por cada
   filtro de usuario.

Si un paso falla, el parquet y ZIP vivos no se modifican.

## 3. Queries entregados

### 3.1 Base diaria

**Archivo:** `query_diario_raw_template.sql`
**Ejecutor:** `pull_data.py`
**Proyecto:** `wmt-intl-cons-mx-users`
**Rango default:** `2025-01-01` a ayer

El query construye grano `Fecha × Item` sin club, uniendo:

- `wmt-edw-prod.MX_WC_VM.SKU_DLY_POS` para venta física, costo y precio real.
- `wmt-mx-dl-controlledmgzn-prod.ecom.Sams_Ventas` para venta `.com`.
- `wmt-edw-prod.MX_WM_VM.CALENDAR_DAY` para repartir cantidades semanales por día.
- `ITEM_DESC` y `Catalogo_Cat_Subcat` para dimensiones.
- `MDSE_INVENTORY` como fallback de costo/precio cuando no existe venta física.

**Racional:** conservar fecha exacta permite recalcular mes, YTD y futuras vistas
diarias localmente. Se usan numeradores ponderados (`Costo_x_Pzas` y
`PrecioLista_x_Pzas`) para evitar promediar promedios. El `FULL OUTER JOIN`
con `.com` no pierde ítems digitales sin venta física.

### 3.2 Margen inicial y sostenido

**Archivo:** `query_margen_inicial_sostenido_diario_template.sql`
**Ejecutor:** `pull_margen_todos_deptos.py`

- **Margen inicial / Netships:** `WEEKLY_STORE_SHIPS`, usando `SHIP_COST` y
  `SELL_PRICE` prorrateados por piezas diarias.
- **Margen sostenido / MUMD:** `SKU_TY_DLY_MUMD`, usando delta de retail
  pre vs. current y clasificación MD/MU por `EVENT_ID`.
- Ambas fuentes se unen a grano `Fecha × Item` y después al parquet base.

**Racional:** el margen debe corresponder al momento histórico del artículo,
no aplicar el costo/precio de hoy retroactivamente a 2025. La equivalencia de
`SELL_PRICE` con retail Netships queda como punto de validación de negocio.

## 4. Costos y guardrails

- Base diaria: aproximadamente 14.66 GB por refresh, según documentación de la
  rutina; escala principalmente con el rango de fechas.
- Margen: aproximadamente 39 GB por refresh; costo fijo observado aunque cambie
  filtro/rango, porque el filtro se aplica después del escaneo de tablas base.
- Total esperado: ~54 GB por corrida semanal.
- `MIN_CATEGORIAS_ESPERADAS = 60`; si la cobertura es menor, se aborta.
- El número de filas del merge debe ser idéntico al de la base.
- La app debe cerrarse si DuckDB mantiene el parquet abierto y bloquea el replace.

No bajar estos guardrails para “hacer pasar” una corrida. Eso solo fabrica un
histórico elegante y equivocado, que es la forma más cara de estar equivocado.

## 5. Racional funcional

- **Parquet + DuckDB:** filtros rápidos y reproducibles sin costo BQ por click.
- **Grano diario:** habilita roll-ups mensuales/YTD y análisis de margen correcto.
- **Elasticidad unitaria:** no se presenta como medición causal; es un escenario
  de referencia. Precio nuevo cambia piezas en sentido inverso y mantiene venta
  monetaria aproximada constante.
- **Piezas actuales:** dato real YTD convertido a promedio mensual; no es input
  libre, para evitar escenarios incompatibles con la venta observada.
- **Recuperación de utilidad:** muestra piezas necesarias tras descuento; si el
  margen unitario queda en cero/negativo, marca el escenario como no recuperable.
- **Cálculos client-side:** elasticidad y forecast no disparan consultas nuevas.
- **CSV:** cuatro descargas — resumen, tabla de datos, elasticidad y forecast —
  con BOM UTF-8, escapado correcto y timestamp.

## 6. Operación y entrega

```cmd
cd Tableros-E-Catman-s\Pipeline_Compartido_Equipos\historico_app_v2
.venv\Scripts\python.exe setup_scheduler.py query
.venv\Scripts\python.exe setup_scheduler.py run
.\INICIAR_MINI_APP.bat
```

El ZIP generado por `package_zip.py` es el artefacto compartible. No incluir
`.env`, perfiles de navegador, credenciales, CSV temporales ni el parquet si
la política de distribución requiere un paquete liviano; entregar el snapshot
solo por el canal aprobado.

## 7. Checklist de aceptación BI

- [ ] `pull_data.py` usa proyecto BQ explícito y 76 categorías.
- [ ] Fecha final es ayer, no el día incompleto actual.
- [ ] Base contiene dimensiones, venta física, venta `.com`, costo y precio.
- [ ] Query de margen devuelve cobertura suficiente y columnas MD/MU.
- [ ] Merge no cambia número de filas.
- [ ] Parquet vivo tiene backup y reemplazo atómico.
- [ ] App levanta en `127.0.0.1:8422`.
- [ ] Filtros, tablas, simulador y cuatro CSV funcionan con el snapshot.
- [ ] El paquete compartido no contiene credenciales ni archivos temporales.
- [ ] La tarea semanal requiere sesión Windows iniciada y VPN/Eagle WiFi.

## 8. Limitaciones que BI debe conocer

- La app no sustituye tableros oficiales ni publica Puppy Pages.
- El filtro tienda-ítem puede requerir consulta en vivo según la implementación;
  revisar `db.py` antes de cambiar el modelo.
- Margen inicial usa `SELL_PRICE` como proxy de retail Netships; requiere validación
  semántica con negocio.
- El costo de margen es recurrente y no debe agregarse a una tarea diaria sin
  aprobación explícita.
