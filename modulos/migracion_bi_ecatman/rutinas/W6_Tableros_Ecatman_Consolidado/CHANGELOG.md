## 2026-12-16 — Descargas y cruce normalizado de Journey digital + KW

- El módulo embebido de Journey digital agrega descargas CSV para el detalle filtrado por artículo y el resumen filtrado de KW.
- El cruce Adobe KW Search ↔ KW de Riversand/descripción ahora normaliza mayúsculas, acentos y espacios; antes la comparación exacta dejaba el módulo KW sin coincidencias útiles.
- Las KW editoriales de Riversand ahora se conservan junto con los términos extraídos de la descripción, sin duplicados.

## 2026-12-03 — Velocity por canal en BQ

- La plantilla compartida `catman_equipos/query_item_total_template.sql` agrega velocity por día calendario para Piso, .com y Total en YTD, MTD, L7D y A la Mexicana.
- Los seis tableros de equipos heredarán las columnas en la hoja/explorador BQ sin duplicar lógica por equipo.

## 2026-12-02 — FCST diciembre 2026

- Los 7 tableros oficiales ahora leen `FCST DIC 2026 VF.xlsx` desde `E-Catman/FCST/`.
- El target usado por categoría/squad es `BP Dic 2026`; `FCST Vo Bo` queda como referencia del forecast central.
- Se elimina la alineación heredada de noviembre: el BP de diciembre ya es el target VF aprobado.
- La pestaña 3 se etiqueta como `Diciembre 2026 — resultados y FCST`; el corte de resultados es `01-dic-2026` al último día cargado, comparado contra las mismas fechas de diciembre 2025.

## 2026-11-30 — Journey digital + KW por equipo

- La pestaña **Journey digital + KW** queda disponible en los seis tableros oficiales de W6, además de Abarrotes.
- Cada tablero se construye con el cruce Adobe Product ID + Riversand + KW Search y se restringe al inventario oficial del equipo; no se reutiliza el universo de Abarrotes.
- `build_journey.py` corre después de `build_merge.py` y antes de `build_dashboard.py`; W6 lo regenera automáticamente.
- La vista mantiene métricas TM/TW/TY, OOS, ATC, conversión, categorías, subcategorías, KW asignadas y búsqueda interna.

## 2026-11-25 — Tendencia mensual 2025/2026

- La reconstrucción diaria de los seis tableros E-Catman usa las plantillas compartidas `catman_equipos/pipeline/templates/tpl_tab2.html` y `tpl_tab2.js`, incluyendo selector de año, eje mensual, ventas en pesos, piezas y crecimiento vs LY.
- W6 regenera estos componentes automáticamente en cada corrida de `run_team_pipeline.py --all`; no se requiere una actualización manual adicional de los HTML.
- Noviembre 2026 se etiqueta como parcial hasta contar con el cierre mensual.

## 2026-10-31 — FCST noviembre alineado

- W6 usa `FCST NOV 2026 V6 CW Curvas 02-10-2026.xlsx`, hoja `FCST Nov`, para el FCST por categoría.
- Las ventanas de venta se actualizan a Fin irresistible 03-18 nov, Cupón 10% 24-29 nov y total 01-30 nov.
- El origen diario oficial de W10 es `FCST Final Noviembre Total Dia.xlsx`; sus totales VF/MG/AyC sirven como control de conciliación del V6.
- Se agregó `fcst_alignment.py`: el detalle V6 se escala por 1.0054562108 para que el total FCST de W6 cierre exactamente contra VF oficial, sin cambiar el reparto relativo por categoría.

## 2026-10-20 — Corrida W6 y fix de `finalize_sept.py`

- La primera corrida se detuvo en Perecederos por `NameError: area is not defined` y por serializar una variable inexistente (`payload`). Se corrigió el builder genérico usando `cfg['area']` y serializando `data`, sin cambiar la lógica de negocio.
- Se relanzó la corrida completa con corte 2026-10-19: 8/8 tableros generados, gate final OK con categorías, subcategorías e items representativos de octubre.
- Integridad no bloqueante OK: Total Departamentos 209.9% y Abarrotes 254.0% vs baseline de 7 días.
- Publicación en Puppy Pages sigue pendiente manual.

## 2026-10-13 — Fix definitivo de payload FCST octubre

- Causa: los builders generaban/consumían `sept_data.json` para la pestaña vigente de octubre; el fallback de algunos builders permitía que un snapshot viejo o vacío ganara silenciosamente.
- Fix: octubre ahora usa contrato explícito `oct_data.json` en Abarrotes y en los 6 equipos/Total Departamentos. `sept_data.json` queda solo como histórico.
- Gate reforzado: valida también que `kpis.fcst_total` sea numérico y positivo, además de categorías, eventos, subcategorías e items representativos.
- Regenerados localmente los 8 HTML usando los CSV/JSON existentes, sin ejecutar una nueva consulta BigQuery. Gate final: 8/8 OK.


- Se regeneraron los 8 tableros con la corrida W6. Query combinado: 155,638 filas, 77 categorías detectadas, 17.236 GB billed.
- Gate final OK: los 8 dashboards tienen octubre, desglose de subcategorías e items representativos.
- El chequeo de integridad reportó alerta no bloqueante: venta .com del 06-oct = 11.8% del promedio de los 7 días previos. No se publicó como "integridad OK" sin dejar la alerta explícita.
- Se corrigió el orquestador W6 para incluir `merge_margen.py` antes de `finalize_explorer.py` en el refresco downstream de Abarrotes. Sin ese paso, el explorador fallaba con `KeyError: Margen_Inicial_Retail_YTD` tras regenerar `merged_full.csv`.
- Puppy Pages: se republicaron los 8 tableros con corte 2026-10-06: Abarrotes v47, Perecederos v42, Impulso v42, Seasonal v42, Apparel v42, Tecnología v42, Salud y Bienestar v42 y Total Departamentos v40. Para Total Departamentos se compactó únicamente el Explorador BQ (se conservaron métricas operativas y columnas LY para totales exactos; se retiraron campos técnicos no usados por esa vista), bajando el HTML a 36.21 MB sin quitar la pestaña de octubre.


- Se detectó que el query standalone histórico de Abarrotes no entregaba las seis columnas `Com_Pesos_OCT_*`; por eso la pestaña mostraba eventos en cero aunque el query consolidado W6 sí tenía la información.
- Se agregó `tablero_insights_com_abarrotes/merge_october_metrics.py`, que reutiliza los cortes octubre del CSV consolidado W6 por `Item_Nbr`, sin pagar un segundo escaneo de BigQuery.
- W6 ahora integra esos cortes después de `split_by_team.py` y reconstruye los pasos downstream de Abarrotes antes de continuar.
- Se corrigió la etiqueta de Total Departamentos de `Septiembre: FCST y Riesgo` a `Octubre: eventos y FCST`.
- Validación: Abarrotes Come to Join Us TY $86.7M vs LY $42.7M; Total Departamentos TY $318.8M vs LY $199.5M; ambos con FCST por categoría.
- Publicado: Abarrotes v42 y Total Departamentos v36.


- La pestaña 3 de Total Departamentos ahora usa `FCST OCT 2026 VF Curvas.xlsx` y muestra tres cortes TY/LY comparables: Come to Join Us (01-08 oct), Cupón 10% (20-25 oct) y Total octubre (01-31 oct).
- `query_item_total_template.sql` agrega las métricas `.com` de esos cortes, acotadas al último día cargado para no comparar un TY parcial contra un LY completo.
- El extractor de promos de Abarrotes prioriza `Promos Activas/10.- Octubre/Historicos de precios/Histórico Abarrotes Octubre.xlsx`; validado con 910 filas de Abarrotes.
- Se regeneró localmente Total Departamentos y se corrigió la tarea Task Scheduler para usar el venv propio de W6, no el intérprete de W5.
- No se publicó: la alerta de integridad de ventas sigue siendo una barrera manual de publicación.


El pipeline V1 (`tablero-total-departamentos`) ya no corre diariamente.
`main.py` conserva la misma rutina W6, pero ejecuta el paso 9 únicamente
cuando el día local es lunes (`weekday() == 0`). De martes a domingo lo
omite y lo deja registrado en `run.log`. Así se conserva la actualización
del CSV descargable una vez por semana y se evita repetir el query de
~4 TB seis veces innecesariamente.


## 04-sep-2026 (noche) — Se agrega el V1 legado como paso 9, no bloqueante (con luz verde EXPLICITA sobre el costo recurrente)

Alberto pidio explicitamente sumar el tablero **V1 legado** de Total
Departamentos (`tablero_total_departamentos_v1/`, slug de Puppy Pages
`tablero-total-departamentos`) a la programacion diaria, junto con los
other 8 tableros. Antes de tocar nada se le advirtio 2 veces el costo
real (~2.7-3.9 TB de BigQuery **por corrida, cada dia**, por el bloque
de Impresiones Adobe sin filtro de categoria de ese query legado) --
confirmo explicitamente que entendia el costo y queria automatizarlo
de todos modos.

**Gap descubierto antes de automatizar:** el HTML de ese tablero
(`current_live.html`) traia los KPIs/tablas (DEPTOS, TOP20) **hardcodeados
en JS**, snapshot fijo del 02-sep-2026. Refrescar solo el CSV
(`run_query.py`) NO iba a actualizar lo que se ve en pantalla -- hacia
falta escribir el "build" que le faltaba a este pipeline desde el
principio. Se crearon 3 archivos nuevos:

- **`template.html`** -- copia de `current_live.html` con placeholders
  (`{{DEPTOS_JS}}`, `{{TOP20_JS}}`, `{{ITEMS_TOTALES}}`, `{{COSTO_BQ}}`,
  etc.) en vez de datos fijos.
- **`build_dashboard.py`** -- lee el CSV + `run_metadata.json`, agrupa
  por `Departamento` (venta/piezas/impresiones/inventario) y calcula
  el Top 20 por `Total_Pesos_YTD`, rellena el template y escribe
  `current_live.html`. Bug encontrado y corregido en la primera prueba:
  `Item_Nbr` llegaba como `float64` (por NaNs mezclados en la columna)
  y se veia "954468.0" en vez de "954468" en la tabla Top 20 -- se
  agrego `_fmt_item_nbr()` para castear a `int` de forma segura.
- **`sync_github.py`** -- valida el CSV, sincroniza el archivo al repo
  `albertoflores-rgb/Tableros-E-Catman-s` y hace commit/push para que el
  enlace de descarga del slug `tablero-total-departamentos` no quede
  congelado. Si falla, el paso V1 completo queda no bloqueante desde W6.

Tambien se agrego a `run_query.py` el guardado de `run_metadata.json`
(bytes facturados reales + fecha de la corrida), para que el KPI de
"Costo BQ" del HTML muestre el numero REAL de cada corrida en vez de
un "~3.8 TB" hardcodeado que podia quedar desactualizado.

**Venv dedicado nuevo**: `tablero_total_departamentos_v1/.venv/`
(pandas, google-cloud-bigquery, db-dtypes, pyarrow) -- no existia
antes porque el pipeline nunca se habia pensado para correr
desatendido.

**Integracion en W6** (`config.py` + `main.py`):

- Nuevas constantes `V1_LEGACY_KEY`, `V1_LEGACY_DIR`,
  `V1_LEGACY_VENV_PYTHON`, `V1_LEGACY_PIPELINE`. A proposito NO entran
  en `ALL_HTML_TEAMS`/`EXECUTION_ORDER` (viven fuera de ese patron
  porque el HTML no sigue la convencion `<html_name>/<html_name>.html`
  y porque el paso es opcional/no bloqueante).
- `run_script_nonblocking()` gano un parametro `python_exe` (antes
  hardcodeaba `sys.executable`) para poder invocar el V1 legado con SU
  PROPIO venv, igual patron que `run_script()` ya tenia para Abarrotes.
- Nuevo **paso 9** al final de `main()`, DESPUES de que los 8 tableros
  reales ya terminaron: corre `run_pipeline.py` con el venv del V1 via
  `run_script_nonblocking`. Un fallo aqui (incluido el tope de
  seguridad de 5 TB de `run_query.py`) solo genera un AVISO en el log
  -- nunca detiene ni afecta a los 8 tableros reales, que ya quedaron
  listos y publicables antes de llegar a este paso.
- Bug propio detectado y corregido durante la edicion: un
  `replace_in_file` se comio por accidente el bloque
  `if __name__ == "__main__": main()` dejando una llamada recursiva a
  `main()` dentro de si misma -- corregido antes de dar por buena la
  integracion (validado con `py_compile`).

**Validado sin gastar BQ de mas**: se probo `build_dashboard.py` de
forma aislada copiando el CSV real (ya recuperado horas antes desde
Git LFS, ver commit `603dee9` de `Tableros-E-Catman-s`) -- generó
correctamente `current_live.html` con 232,716 items y 9 departamentos.
NO se disparo una corrida real de `run_query.py --execute` durante esta
sesion -- el primer cobro real de este paso ocurrira en la proxima
corrida programada de `TablerosEcatmanConsolidado700AM` (05-sep-2026
07:00 AM) o la proxima vez que alguien fuerce `setup_scheduler.py run`.

**Como revertir si el costo deja de valer la pena**: comentar/quitar el
bloque "9. V1 LEGADO" en `main.py` -- no hace falta tocar Task
Scheduler de nuevo, la tarea sigue siendo la misma, solo cambia lo que
hace `main.py` internamente.

## 03-sep-2026 (tarde) — Promoción a producción (Fase 4)

A petición explícita de Alberto ("luz verde para promover W6 a
producción AHORA"):

- **Nuevo `setup_scheduler.py`** para W6, mismo patrón/estructura que
  W4/W5 (comandos `install`/`query`/`run`/`delete`, mismo estilo de
  XML de tarea y logging). Tarea: `TablerosEcatmanConsolidado700AM`,
  diaria 07:00 AM (mismo horario en el que arrancaba W5 -- ahora
  Abarrotes corre primero dentro del mismo `main.py` y todo termina
  junto).
- **Tarea registrada** en Windows Task Scheduler vía
  `setup_scheduler.py install`, verificada con `query` (próxima
  ejecución: 05-sep-2026 07:00 AM tras la corrida de prueba del
  mismo día).
- **Las 2 tareas viejas quedaron DESHABILITADAS** (no borradas, para
  poder hacer rollback si hace falta):
  - `TableroInsightsComAbarrotes830AM` (W4) → Deshabilitado
  - `TablerosEquiposEcatman700AM` (W5) → Deshabilitado
  Ambas verificadas con `schtasks /Query` mostrando `Estado: Deshabilitado`
  y `Hora próxima ejecución: N/A`. Se usó `schtasks /Change /TN "<nombre>"
  /DISABLE` directo (ni W4 ni W5 tienen comando `disable` en su
  `setup_scheduler.py`, solo `install/query/delete/run`).
- **Corrida de prueba final** disparada con
  `setup_scheduler.py run` (equivalente a como la disparará el
  scheduler real todos los días): 03-sep-2026, 11:30:08–11:36:35
  (~6 min 27 seg). Los 8 tableros (Abarrotes + 6 equipos + Total
  Departamentos) se regeneraron sin FALLO en `run.log` (W6) ni en el
  `run.log` propio de Abarrotes (W4) -- confirmado con PowerShell
  `Select-String` (0 coincidencias de "FALLO"/"Traceback"/"ERROR" en
  ambos), no solo con ausencia de excepción en consola. Los 8 HTML
  quedaron con timestamp fresco (11:31–11:36 AM) y se commitearon +
  pushearon a `Tableros-E-Catman-s` (commit `3751170`), además del CSV
  crudo de Total Departamentos. Los 8 se republicaron en Puppy Pages
  preservando slugs (Abarrotes → v9, los 6 equipos → v7 c/u, Total
  Departamentos → v3).
- **Documentación actualizada**: README.md de W6 (sección "Promover a
  producción" ahora es "Promoción a producción — COMPLETADA"), README
  de W4 y W5 (nota clara de que sus tareas quedaron deshabilitadas y
  reemplazadas por W6, para que nadie las reactive pensando que siguen
  siendo la fuente de verdad), y `DASHBOARD_TRACKER.md`.
- **Sin cambios de código/lógica** en esta promoción -- únicamente se
  agregó el orquestador de Task Scheduler (`setup_scheduler.py`) y se
  reordenó qué tareas están activas. `main.py`/`config.py` de W6 no se
  tocaron.

## 04-sep-2026 — Abarrotes se suma al mismo flujo (Fase 3, prueba manual)

- A petición de Alberto: la MISMA rutina W6 ahora orquesta también
  Abarrotes, para que un solo `main.py` cubra los 8 tableros
  (Abarrotes + 6 equipos + Total Departamentos). NO se tocó la lógica
  interna de Abarrotes (queries, parrilla 10+1, promos, Explorador,
  FCST, evento "A la Mexicana") — solo cambió QUIÉN la dispara.
- **Nuevo paso 0**: `main.py` invoca
  `rutinas/W4_Tablero_Insights_Com_Abarrotes/main.py` como subproceso,
  usando explícitamente el venv PROPIO de W4
  (`W4_.../.venv/Scripts/python.exe`), NUNCA `sys.executable` (que
  apuntaría al venv de W6). Se agregó el parámetro `python_exe` a
  `run_script()` para soportar esto sin duplicar la función.
- **Orden elegido**: Abarrotes PRIMERO, antes del query combinado de
  los 6 equipos. Dos razones: (a) es el pipeline más largo/rico (8
  pasos) — conviene detectar fallas temprano; (b) se confirmó por
  código que Abarrotes y el query combinado usan HOY el MISMO proyecto
  BQ (`wmt-intl-cons-mx-users`) — se corren SIEMPRE secuenciales, nunca
  en paralelo, para no competir por cuota del mismo proyecto (mismo
  motivo del escalonamiento 7:00/8:30 AM que tenían W5/W4 en
  producción). Esto corrige una suposición previa (documentada por el
  usuario) de que eran proyectos BQ distintos — hoy son el mismo,
  verificado con `grep` sobre el código real de ambos pipelines.
- **Chequeo de integridad extendido**: se agregó una segunda llamada a
  `catman_equipos/validate_integrity.py --cats 41,43,46,49,53,68`
  (Abarrotes), reutilizando el MISMO script genérico que ya soportaba
  `--cats` desde su creación — no se escribió código nuevo de
  integridad, solo se agregó la llamada. Sigue siendo NO bloqueante.
  La lista de categorías se importa de `catman_equipos/teams_config.py
  ::ABARROTES_CAT_NBRS` (no se hardcodeó una tercera copia).
- **`config.py`**: nuevas constantes `ABARROTES_KEY`,
  `ABARROTES_HTML_DIR`, `ABARROTES_ROUTINE_DIR`,
  `ABARROTES_VENV_PYTHON`, `ABARROTES_MAIN`, `ABARROTES_ROUTINE_LOG`,
  `EXECUTION_ORDER` (nuevo orden explícito de ejecución/apertura:
  Abarrotes → 6 equipos → Total Departamentos). `ALL_HTML_TEAMS` ahora
  incluye Abarrotes para que `html_path()` funcione igual para los 8.
- **Corrida real de validación end-to-end (03-sep-2026, 10:27-10:34,
  ~7 min 16 seg total)**:
  - Abarrotes: pipeline completo (8 pasos) sin FALLO, ~93 seg. BQ
    billed: 16,258,170,880 bytes (16.26 GB) en `wmt-intl-cons-mx-users`
    — IGUAL de caro que el query combinado (confirma que el costo lo
    domina el escaneo de las tablas base YTD, no el número de
    categorías, igual que ya se había confirmado para el query
    compartido). Este costo NO es nuevo: es el mismo que ya se pagaba
    corriendo W4 standalone cada día a las 8:30 AM — W6 no lo duplica,
    solo lo reordena dentro de la misma corrida.
  - Query combinado (6 equipos + Total Departamentos + huérfanas):
    16,258,170,880 bytes (16.26 GB), sin cambio vs corridas previas.
  - Chequeo de integridad universo (6 equipos+huérfanas): 0 bytes
    billed (cache hit de BigQuery, mismo query corrido <24h antes en
    una prueba anterior el mismo día) — sin alerta.
  - Chequeo de integridad Abarrotes (nuevo): 65,011,712 bytes (~0.065
    GB) — sin alerta.
  - **Costo total BQ de esta corrida de prueba**: ~32.58 GB billed
    (16.26 Abarrotes + 16.26 combinado + 0 + 0.065 integridad).
  - Los 8 HTML generados y abiertos sin FALLO en ningún `run.log`
    (revisado con PowerShell `Select-String`, 0 coincidencias de
    "FALLO"/"Traceback"/"ERROR" en `W6/run.log` y en `W4/run.log`).
- **Pendiente para producción**: ver checklist actualizado en
  README.md, sección "Promover a producción" (ahora incluye
  deshabilitar TANTO `TablerosEquiposEcatman700AM` como
  `TableroInsightsComAbarrotes830AM`).

## 03-sep-2026 — Creación (Fase 2, prueba manual)

- Rutina nueva, NO registrada en Task Scheduler todavía. Creada a
  petición explícita de Alberto/usuario para consolidar en un solo
  `main.py` el refresh de los 6 tableros de equipo + el nuevo 7mo
  tablero "Total Departamentos".
- **Venv**: copiado físicamente (via `robocopy`) del venv de
  `W5_Tableros_Equipos_Ecatman/.venv` en vez de crear uno desde cero
  con `pip install` contra el mirror interno de Walmart. Decisión
  pragmática: mismas dependencias exactas (pandas 3.0.5,
  google-cloud-bigquery, openpyxl, db-dtypes) ya validadas y
  funcionando en W5, se evita el riesgo/tiempo de una instalación de
  red durante una fase de prueba manual. Si se promueve a producción,
  considerar si vale la pena tener un venv verdaderamente independiente
  (hoy son dos copias físicas separadas, no comparten archivos).
- **Flujo**: run_query_combined.py (universo 76 cats) -> split_by_team.py
  (7 CSVs) -> validate_integrity.py (no bloqueante) ->
  run_team_pipeline.py --all (6 equipos) -> build_total_departamentos.py
  (7mo tablero).
- **Primera corrida real de validación (03-sep-2026, 09:54-09:58 AM)**:
  - BigQuery: 16,258,170,880 bytes billed (16.26 GB) para el query
    combinado de 77 categorías (76 + la categoría 36 inválida heredada
    de `teams_config.py['apparel']`, que no aporta filas -- ver nota
    en `catman_equipos/teams_config.py`).
  - 154,815 filas totales en el CSV combinado / Total Departamentos.
  - `validate_integrity.py`: venta de ayer (02-sep-2026) $39,909,130.12
    vs promedio de 7 días previos $59,205,336.50 -- ratio 67.4%, sin
    alerta (umbral 30%). Confirma que la corrección de latencia de
    datos diagnosticada el mismo día sigue en verde.
  - 7 HTML generados sin FALLO en `run.log` (ver ese archivo para el
    detalle completo por equipo).
  - Los 7 tableros publicados en Puppy Pages (6 republicados v4->v5,
    Total Departamentos publicado por primera vez).
- **Sin cambios a W5**: `rutinas/W5_Tableros_Equipos_Ecatman/main.py`
  no se tocó. Como efecto secundario de ampliar
  `catman_equipos/run_query_combined.py` al universo completo, la
  corrida diaria de W5 (7:00 AM) también generará de ahora en adelante
  `raw_bq_item_total_total_departamentos.csv`, pero W5 NO construye el
  HTML de Total Departamentos (su `run_team_pipeline.py --all` solo
  itera sobre los 6 equipos reales en `teams_config.TEAMS`, no sobre
  `EXTRA_TEAMS`). Sin impacto en el comportamiento/artefactos de
  producción de W5 más allá de un CSV intermedio adicional sin costo.
