# Queries E-Catman — 6 equipos (Perecederos, Impulso, Seasonal, Apparel, Tecnologia, Salud y Bienestar)

Misma logica que `tablero_insights_com_abarrotes/query_item_total_abarrotes.sql`
(v4.2 — 4 momentos YTD/MTD/L7D/AMX, grano Item Total), pero **parametrizada**
para no tener que clonar 500+ lineas de SQL por cada equipo.

## Por que un template en vez de 6 copias

Si cada equipo tuviera su propia copia completa del `.sql`, cualquier fix a
la logica compartida (ej. el bug de `Fecha_Inicio/Fecha_Fin` duplicando
filas que ya se corrigio una vez en Abarrotes) habria que repetirlo a mano
en 6-7 archivos, cada vez. En vez de eso:

- **`query_item_total_template.sql`** — el query, UNA sola vez. El filtro
  de categorias es el parametro `@cat_filter` (`ARRAY<INT64>`), no un
  `WHERE ... IN (41, 43, ...)` hardcoded.
- **`teams_config.py`** — la UNICA fuente de verdad de que categoria le
  toca a cada equipo. Para ajustar categorias de un equipo: edita la
  lista aqui, no el `.sql`.
- **`run_query_team.py`** — arma el parametro desde `teams_config.py` y
  corre el query para el equipo que le pidas.

El query de Abarrotes (`tablero_insights_com_abarrotes/query_item_total_abarrotes.sql`)
se dejo **intacto** — ya esta probado y programado en la rutina diaria de
las 8:30 AM, no valia la pena arriesgar esa automatizacion solo para
des-hardcodear su filtro.

## Uso -- RECOMENDADO: una sola pasada combinada (barato)

```
python run_query_combined.py     # jala BQ UNA vez, para las categorias de los 6 equipos juntas
python split_by_team.py          # separa el CSV combinado en 1 archivo por equipo (gratis, pandas local)
```

Esto genera `raw_bq_item_total_<team_key>.csv` para cada uno de los 6
equipos, con **una sola** corrida de BigQuery (~19.3 GB) en vez de 6.
Usar este flujo siempre que se vayan a refrescar VARIOS equipos a la vez
(ej. una rutina diaria automatizada que los corra a todos).

## Uso alterno: un equipo suelto (para pruebas rapidas o ajustes puntuales)

```
python run_query_team.py --list                 # ver los 6 equipos disponibles
python run_query_team.py perecederos             # corre el query SOLO para Pacheco/Perecederos
```

Ojo: esto paga el escaneo completo (~19.3 GB) igual que si pidieras
todos los equipos -- util si solo necesitas refrescar 1 equipo, pero si
vas a correr 2 o mas, siempre sale mas barato usar el flujo combinado
de arriba.

## Equipos y categorias (tal como las paso Alberto, 01-sep-2026)

| team_key | Owner | Area | Cat_Nbr |
|---|---|---|---|
| `perecederos` | Pacheco | Perecederos - Deli Fresh y Congelados | 42,44,38,56,72,77,76,39,57,59,91,79 |
| `impulso` | Kevin | Impulso | 1,19,28,40,48,52,55,58 |
| `seasonal` | Nat / Dani | Seasonal | 7,9,10,69,12,11,16,14,18,17,51,78,85,83,92,50,94 |
| `apparel` | Dani | Apparel | 21,22,23,26,33,34,36,63,66,67 |
| `tecnologia` | Valeria | Tecnologia | 3,5,6,15,29,31,32,60,61,71,81,98 |
| `salud_bienestar` | Estef | Salud y Bienestar | 2,4,8,13,27,47,54 |

**Categoria 51 -- resuelto (01-sep-2026):** confirmado con Alberto que
es exclusiva de `seasonal`. Se quito de `impulso` (era un typo de
copy-paste, no una categoria compartida).

## Optimizacion de costo aplicada (01-sep-2026)

**Confirmado con `bq --dry_run`:** el query de las 66 categorias
combinadas (union de los 6 equipos) escanea el MISMO ~19.3 GB que
cualquier query de un solo equipo. Esto prueba que el costo esta
dominado por el escaneo COMPLETO de las tablas base, no por cuantas
categorias trae el filtro -- correr 6 queries separados = pagar ese
mismo escaneo 6 veces (~116 GB). Correr 1 query combinado + separar en
pandas localmente = ~19.3 GB una sola vez. **Ahorro: ~83% (6x mas barato)**
contra correr los 6 equipos por separado.

Si mas adelante se automatiza esto en un Task Scheduler diario (como ya
hace Abarrotes), usar SIEMPRE `run_query_combined.py` + `split_by_team.py`,
nunca 6 llamadas a `run_query_team.py`.

## Nota de costo (ya resuelta, contexto historico)

El filtro `Cat_Nbr` se aplica hasta el `WHERE` final, DESPUES de
escanear inventario/ventas de TODA la tienda — por eso los 6 equipos
(y Abarrotes) muestran el MISMO upper bound de ~19.3 GB en el dry_run
sin importar cuantas categorias tenga cada uno, sin importar si se
corren juntos o separados. Esto es heredado del diseño original de
Abarrotes (el filtro de `cte_inventario_item` esta comentado/inactivo a
propósito), no es un bug nuevo de este template. La solucion NO fue
mover el filtro dentro del SQL (mover un WHERE no reduce bytes
facturados en BigQuery salvo que sea una columna de particion/cluster,
y `Cat_Nbr` no lo es en estas tablas) -- la solucion real fue dejar de
correr el mismo escaneo completo 6 veces.

## Siguiente paso (pendiente, NO incluido en esta entrega)

Esto es solo la capa de queries. Falta, por equipo, cuando Alberto lo pida:
build_merge.py / finalize_*.py / plantillas HTML — el mismo patron de
`tablero_insights_com_abarrotes/`, adaptado a lo que cada area necesite
ver (las tablas de "Fiestas Patrias"/Sept FCST de Abarrotes son
especificas de esa area, no aplican tal cual a Apparel o Tecnologia).
