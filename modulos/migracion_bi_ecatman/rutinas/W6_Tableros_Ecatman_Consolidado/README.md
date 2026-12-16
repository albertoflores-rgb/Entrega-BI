# W6 — Tableros Ecatman Oficiales (Abarrotes + 6 equipos; Total Departamentos omitido)

**Estado: EN PRODUCCIÓN (promovida 03-sep-2026, con luz verde de Alberto).**
Esta rutina REEMPLAZA a `W5_Tableros_Equipos_Ecatman` (6 equipos, antes
7:00 AM) y a `W4_Tablero_Insights_Com_Abarrotes` (Abarrotes, antes 8:30
AM). Tarea nueva en Windows Task Scheduler: `TablerosEcatmanConsolidado700AM`,
diaria a las 07:00 AM. Las 2 tareas viejas (`TablerosEquiposEcatman700AM`
y `TableroInsightsComAbarrotes830AM`) quedaron **DESHABILITADAS** (no
borradas, por si hace falta rollback) el mismo día — ver CHANGELOG.md
para el detalle completo de la promoción.

## Qué hace

Corre en un solo `main.py` los 7 tableros oficiales de E-Catman. **Total Departamentos queda omitido de las actualizaciones diarias y del gate hasta nuevo aviso.**

0. **Abarrotes** (agregado 04-sep-2026) — invoca
   `rutinas/W4_Tablero_Insights_Com_Abarrotes/main.py` TAL CUAL, como
   subproceso, usando el **venv PROPIO de esa rutina**
   (`W4_.../.venv/Scripts/python.exe`) — nunca el venv de W6. Corre
   PRIMERO (ver "Abarrotes en W6" abajo para el porqué). Su código,
   queries, venv y proyecto BQ siguen siendo standalone — W6 solo
   decide CUÁNDO se dispara, no CÓMO corre por dentro.

Después, los 5 pasos de la Fase 2 (03-sep-2026):

1. `run_query_combined.py` (vive en `catman_equipos/`) — UNA sola
   consulta a BigQuery para el universo COMPLETO de categorías (76:
   los 6 equipos de E-Catman + Abarrotes + 5 categorías "huérfanas" —
   ver `catman_equipos/teams_config.py::all_cat_nbrs_universe()`).
   Costo real confirmado: ~16-18 GB, IDÉNTICO a pedir solo 66
   categorías (el costo lo domina el escaneo completo de las tablas
   base, no el tamaño del filtro — confirmado con `bq --dry_run`).
2. `split_by_team.py` — separa el CSV combinado en 7 archivos (6
   equipos + `total_departamentos`), local, sin costo BQ adicional.
3. `validate_integrity.py` — chequeo de integridad NO BLOQUEANTE:
   venta .com de ayer vs promedio de los últimos 7 días. Alerta (pero
   NO detiene el pipeline) si cae por debajo del 30%. Ver docstring del
   script para el detalle completo de por qué existe esto (diagnóstico
   de latencia de datos Sept 1-2, 03-sep-2026).
4. `pipeline/run_team_pipeline.py --all` — pipeline completo de los 6
   equipos reales (igual que W5).
5. `build_total_departamentos.py` — pipeline histórico/consolidado, actualmente omitido de la corrida oficial por decisión operativa.
   (`pipeline/run_team_pipeline.py total_departamentos`), sin DSV y sin
   pestaña 3 (FCST) — ver `catman_equipos/teams_config.py::EXTRA_TEAMS`.

Entre el paso 2 y el 4 también corre un chequeo de integridad NO
BLOQUEANTE dedicado a Abarrotes (mismo script `validate_integrity.py`,
con `--cats 41,43,46,49,53,68` — la lista se importa de
`teams_config.ABARROTES_CAT_NBRS`, nunca se hardcodea una tercera vez).

Al final abre los 7 HTML oficiales resultantes en el navegador (Abarrotes primero, luego los 6 equipos). Total Departamentos no se genera ni se abre.

## Paso 9 — V1 legado de Total Departamentos (lunes, opcional/no bloqueante)

Después de los 8 tableros reales, W6 intenta correr el pipeline del
**V1 legado** (`tablero_total_departamentos_v1/`, slug de Puppy Pages
`tablero-total-departamentos`) **únicamente los lunes**. De martes a domingo
lo omite explícitamente, evitando repetir el query de alto costo (~2.7–3.9 TB)
seis veces innecesariamente.

**Esto se agrego con luz verde EXPLICITA de Alberto**, quien confirmo
entender que implica pagar **~2.7-3.9 TB de BigQuery CADA DIA** (el
bloque de Impresiones Adobe sin filtro de categoria de ese query
legado) -- ver `tablero_total_departamentos_v1/README.md` para el
detalle completo.

Por eso este paso:

- Corre **AL FINAL**, despues de que los 8 tableros reales ya
  terminaron y son publicables.
- Es **NO BLOQUEANTE** (`run_script_nonblocking`, mismo mecanismo que
  `validate_integrity.py`): si falla, o si `run_query.py` se topa con
  su tope de seguridad de 5 TB, el pipeline principal NO se ve
  afectado -- solo se loguea un AVISO.
- Usa su PROPIO venv (`tablero_total_departamentos_v1/.venv/`), nunca
  el de W6 (mismo patron que Abarrotes).
- Internamente corre `run_pipeline.py`, que encadena
  `run_query.py --execute` (refresca el CSV) y `build_dashboard.py`
  (regenera `current_live.html` con KPIs/tablas frescos -- el HTML NO
  se actualiza solo con el CSV, por eso hizo falta escribir ese script
  nuevo).

Si en algun momento se decide que este costo YA NO vale la pena pagar
a diario, revertir es sencillo: comentar/quitar el bloque "9. V1
LEGADO" en `main.py` (no hace falta tocar Task Scheduler de nuevo, ya
que vive dentro del mismo `main.py` que corre la tarea existente).

## Abarrotes en W6 (04-sep-2026) — por qué y cómo

**Por qué va PRIMERO:** es el pipeline más largo/rico (8 pasos, incluye
leer un Excel de OneDrive para el FCST, cruce de promos vigentes y el
Explorador BQ) — conviene enterarse temprano en la corrida si algo va
a fallar ahí, antes de gastar los ~9 min del query combinado.

**Por qué es SECUENCIAL y no en paralelo:** se confirmó por código
(no solo por documentación previa) que Abarrotes
(`tablero_insights_com_abarrotes/run_query.py`) y el query combinado de
los 6 equipos/Total Departamentos (`catman_equipos/run_query_combined.py`)
usan HOY el **mismo proyecto BQ** (`wmt-intl-cons-mx-users`). Correrlos
en paralelo competiría por cuota/slots del mismo proyecto — el mismo
motivo por el que W4 y W5 estaban escalonados 7:00/8:30 AM en
producción. Si en el futuro cambian a proyectos distintos, se puede
reevaluar paralelizar.

**Cómo se invoca:** `main.py` corre
`rutinas/W4_Tablero_Insights_Com_Abarrotes/main.py` como subproceso,
con el **venv PROPIO de W4** (`W4_.../.venv/Scripts/python.exe`) — el
mismo patrón usado para invocar `run_team_pipeline.py`, solo que aquí
el intérprete NO es `sys.executable` (el de W6) sino explícitamente el
de W4, porque los dos venvs son copias físicas distintas. El `main.py`
de W4, una vez lanzado con su propio `python.exe`, internamente vuelve
a usar `sys.executable` para sus propios 8 pasos — como ese proceso
YA es el intérprete de W4, todo encadena correcto sin tocar una sola
línea de su lógica interna.

**Qué NO cambió:** el SQL de Abarrotes (`query_item_total_abarrotes.sql`),
su parrilla 10+1, su tracker de promos, la pestaña de Histórico Diario
(sigue sin refrescarse automáticamente, ver README de W4) y el evento
"A la Mexicana" (arranca 9-sep) — todo eso vive intacto en
`tablero_insights_com_abarrotes/`. W6 solo decide CUÁNDO se dispara.

## Gestión de la tarea (Task Scheduler)

```bash
cd rutinas\W6_Tableros_Ecatman_Consolidado
.venv\Scripts\python.exe setup_scheduler.py install   # crear/actualizar (default)
.venv\Scripts\python.exe setup_scheduler.py query      # ver estado / proxima ejecucion
.venv\Scripts\python.exe setup_scheduler.py run         # forzar una corrida ahora
.venv\Scripts\python.exe setup_scheduler.py delete      # eliminar la tarea
```

Tarea en Windows Task Scheduler: `TablerosEcatmanConsolidado700AM`,
diaria a las 07:00 AM. Log de cada corrida en `run.log` (más el `run.log`
propio de W4 para el detalle interno de Abarrotes).

## Cómo correrlo a mano (sin pasar por Task Scheduler)

```bash
cd rutinas\W6_Tableros_Ecatman_Consolidado
.venv\Scripts\python.exe main.py
```

**SIEMPRE con ESE venv** (guardrail del repo) — nunca el intérprete de
sistema. El venv de esta rutina es una COPIA física del venv de W5
(mismas dependencias exactas: pandas, google-cloud-bigquery, openpyxl,
db-dtypes) — ver CHANGELOG.md para por qué se copió en vez de crear uno
desde cero.

Revisa `run.log` después de correr (busca "FALLO"/"Traceback"/"Error")
antes de dar la corrida por buena — no asumas éxito solo porque el
comando terminó sin excepción visible en consola.

## Diferencias vs W4 + W5 (no confundir)

| | W4 (producción, 8:30 AM) | W5 (producción, 7:00 AM) | W6 (esta rutina, prueba manual) |
|---|---|---|---|
| Tableros que genera | 1 (Abarrotes) | 6 (equipos) | 8 (Abarrotes + 6 equipos + Total Departamentos) |
| Universo de categorías en el query BQ | 6 (Abarrotes) | 66 | 76 (mismo costo que 66) + las 6 de Abarrotes (query separado) |
| Chequeo de integridad | No | No | Sí, x2 (universo 6 equipos+huérfanas y Abarrotes por separado), ambos no bloqueantes |
| Venv | Propio de W4 | Propio de W5 | Propio de W6 (para todo, EXCEPTO Abarrotes, que usa el venv de W4) |
| Task Scheduler | DESHABILITADA 03-sep-2026 (`TableroInsightsComAbarrotes830AM`, reemplazada por W6) | DESHABILITADA 03-sep-2026 (`TablerosEquiposEcatman700AM`, reemplazada por W6) | **Sí — `TablerosEcatmanConsolidado700AM`, 07:00 AM (EN PRODUCCIÓN desde 03-sep-2026)** |

`W5/main.py` sigue llamando a `run_query_combined.py` sin argumentos —
como ese script ahora SIEMPRE pide el universo completo (76 cats, ver
`catman_equipos/run_query_combined.py`), W5 automáticamente también
generará `raw_bq_item_total_total_departamentos.csv` como
efecto secundario (gratis), pero **W5 NO construye el HTML de Total
Departamentos** porque su `main.py` solo llama a
`run_team_pipeline.py --all` (que itera sobre los 6 equipos reales,
no sobre `EXTRA_TEAMS`). Esto es intencional: no se quería alterar el
comportamiento de producción de W5 solo por extender el query
compartido.

## Promoción a producción — COMPLETADA 03-sep-2026

Checklist ejecutado con luz verde explícita de Alberto:

1. [x] Se creó `setup_scheduler.py` para W6 (mismo patrón que W4/W5:
       comandos `install`/`query`/`run`/`delete`).
2. [x] Tarea `TablerosEcatmanConsolidado700AM` registrada en Windows
       Task Scheduler (diaria 07:00 AM) y verificada con `query`.
3. [x] Las 2 tareas viejas quedaron **DESHABILITADAS** (no borradas,
       por si hace falta rollback): `TablerosEquiposEcatman700AM` y
       `TableroInsightsComAbarrotes830AM` — vía
       `schtasks /Change /TN "<nombre>" /DISABLE`.
4. [x] Corrida de prueba final vía `setup_scheduler.py run`
       (03-sep-2026, 11:30:08–11:36:35, ~6 min 27 seg): los 8 tableros
       generados sin FALLO en `run.log` (W6) ni en el `run.log` propio
       de Abarrotes (W4) — verificado con PowerShell `Select-String`.
5. [ ] Publicación a Puppy Pages sigue siendo manual (igual que
       W4/W5) — no se automatizó, decisión sin cambios.
6. [x] `DASHBOARD_TRACKER.md` actualizado marcando W4 y W5 como
       reemplazadas por W6 (secciones históricas conservadas).
7. [ ] Pendiente futuro (sin decisión aún): evaluar si
       `validate_integrity.py` debería bloquear la publicación en vez
       de solo alertar.
8. [x] Tiempo total de la corrida de producción confirmado aceptable
       (~6-8 min, dentro de la ventana de 1h configurada en la tarea).

**Rollback**: si algo falla con W6 en producción, reactivar las tareas
viejas con `schtasks /Change /TN "TableroInsightsComAbarrotes830AM" /ENABLE`
y `schtasks /Change /TN "TablerosEquiposEcatman700AM" /ENABLE`, y
deshabilitar `TablerosEcatmanConsolidado700AM` con
`.venv\Scripts\python.exe setup_scheduler.py delete` (o `/DISABLE` vía
schtasks si se prefiere no borrarla).

## Publicar en Puppy Pages

Sigue siendo manual: pídele a Tyzon "publica los 8 tableros de
E-Catman", preservando los slugs existentes (ver `DASHBOARD_TRACKER.md`
sección 10, 11 y 12).
