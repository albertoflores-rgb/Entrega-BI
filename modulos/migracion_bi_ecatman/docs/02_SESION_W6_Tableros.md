# Sesión BI 02 — W6 Construcción de tableros Insights

## 1. Propósito

Construir diariamente los tableros HTML de E-Catman desde una única corrida
parametrizada de BigQuery y pipelines reutilizables. W6 reemplazó las tareas
separadas W4/W5; las tareas antiguas quedan deshabilitadas para rollback.

**Código:** `rutinas/W6_Tableros_Ecatman_Consolidado/`
**Scheduler:** `TablerosEcatmanConsolidado700AM`
**Frecuencia:** diaria, 07:00
**Publicación:** manual en Puppy Pages, conservando slugs existentes

## 2. Alcance actual

La corrida oficial genera Abarrotes y los seis equipos E-Catman mediante un
query combinado. Total Departamentos tiene pipeline propio y debe tratarse como
vista separada según la decisión operativa vigente; no agregarlo al gate diario
sin revisar costo, salida y README actualizado.

Universo del query combinado: 76 categorías — seis equipos, Abarrotes y cinco
categorías huérfanas. La lista es la fuente única de verdad en
`catman_equipos/teams_config.py`.

## 3. Flujo y orden

1. **Abarrotes:** W6 invoca `rutinas/W4_Tablero_Insights_Com_Abarrotes/main.py`
   con el venv propio de W4. Corre primero por ser el pipeline más largo.
2. **BigQuery combinado:** `catman_equipos/run_query_combined.py` ejecuta una
   sola consulta para el universo completo.
3. **Split local:** `split_by_team.py` divide el resultado sin costo BQ adicional.
4. **Integridad:** `validate_integrity.py` compara venta `.com` de ayer contra
   promedio de los siete días anteriores; alerta bajo 30%, pero no bloquea.
5. **Pipelines por equipo:** `pipeline/run_team_pipeline.py --all` aplica las
   mismas plantillas a cada equipo.
6. **Total Departamentos:** solo si la operación lo habilita explícitamente.
7. Se abren los HTML resultantes; publicar en Puppy Pages sigue siendo manual.

La secuencia es deliberadamente serial: Abarrotes y el query combinado usan el
mismo proyecto BQ, por lo que paralelizarlos puede competir por cuota/slots.

## 4. Queries y artefactos entregados

| Artefacto | Uso | Racional |
|---|---|---|
| `catman_equipos/run_query_combined.py` | Ejecuta la consulta BQ para 76 categorías | Una pasada evita seis escaneos repetidos; el costo está dominado por tablas base. |
| `catman_equipos/query_item_total_template.sql` | Query parametrizado por `@cat_filter` | Mantiene un modelo común para equipos; evita SQL duplicado y drift entre tableros. |
| `tablero_insights_com_abarrotes/query_item_total_abarrotes.sql` | Query específico Abarrotes | Conserva lógica de promos, socios `.com` y necesidades particulares del tablero. |
| `catman_equipos/split_by_team.py` | Separación local | No vuelve a consultar BQ; distribuye el resultado por configuración. |
| `catman_equipos/pipeline/run_team_pipeline.py` | Build parametrizado | Reusa `build_merge`, `finalize_data`, forecast/explorer y templates HTML. |
| `catman_equipos/validate_integrity.py` | Control de latencia/anomalías | Chequeo barato de 8 días; alerta sin bloquear para no ocultar datos atípicos. |
| `rutinas/W4_Tablero_Insights_Com_Abarrotes/` | Subpipeline Abarrotes | Se conserva aislado por dependencias, venv y reglas de negocio propias. |

El query de Abarrotes mantiene la pestaña Histórico Diario fuera del refresh
automático porque recorrer `SKU_DLY_POS` desde enero tiene costo/tiempo real.
Ese histórico se refresca manualmente siguiendo el README de W4.

## 5. Racional de construcción

- **DRY:** un pipeline y plantillas para seis equipos; categorías/owners viven en
  `teams_config.py`, no en múltiples scripts.
- **Costo:** un query combinado de ~16–18 GB en vez de seis consultas equivalentes.
  El filtro de categorías no reduce mucho el escaneo porque las tablas base dominan.
- **Separación de responsabilidades:** SQL obtiene datos; split distribuye;
  pipeline transforma; publicación comparte. No mezclar publicación autenticada
  dentro del scheduler.
- **Reproducibilidad:** outputs intermedios (`raw`, `merged`, `explorer`, JSON)
  permiten localizar en qué etapa se rompió un KPI.
- **Integridad no bloqueante:** una caída real de ventas debe verse y registrarse,
  no ocultarse; la decisión de detener publicación queda para el operador.

## 6. Operación

```cmd
cd rutinas\W6_Tableros_Ecatman_Consolidado
.venv\Scripts\python.exe setup_scheduler.py query
.venv\Scripts\python.exe setup_scheduler.py run
```

Revisar `run.log` de W6 y el log del subpipeline W4. No reactivar W4/W5 en
Task Scheduler mientras W6 sea la fuente productiva: produciría duplicidad y
posible competencia por BigQuery.

## 7. Checklist de aceptación BI

- [ ] El inventario de entrada está actualizado y validado.
- [ ] El query corre con `project="wmt-intl-cons-mx-users"` explícito.
- [ ] Categorías reales coinciden con `teams_config.py`.
- [ ] El query combinado se ejecutó una sola vez.
- [ ] Split contiene los equipos esperados y no perdió filas.
- [ ] Integridad de venta ayer/L7D revisada; warnings documentados.
- [ ] Los HTML se generaron con fecha/corte correctos.
- [ ] Se validaron JSON/CSV antes de publicar.
- [ ] Puppy Pages se actualiza manualmente usando el slug existente; no crear
  páginas duplicadas.

## 8. Riesgos conocidos

- Sesión Windows, VPN y OneDrive pueden afectar FCST/promos.
- El Histórico Diario de Abarrotes puede quedar stale si no se refresca manualmente.
- Total Departamentos y la V1 heredada tienen costos y calendarios distintos;
  no asumir que forman parte del gate diario.
