
# Mini-app [v2]: Historico DIARIO 2025 (completo) + YTD 2026 -- TODO EL NEGOCIO

> **Esta es la v2**, vive en su propia carpeta `historico_app_v2/` a
> proposito -- **NO sustituye** a la v1 (`historico_app/`, grano
> mensual, sin Margen Inicial/Sostenido), siguiendo la misma
> convencion de este repo de versionar cambios grandes en vez de
> pisar la version anterior (mismo patron que las series de queries
> "Adobe Impresiones Item"). Corre en el puerto **8422** (v1 sigue en
> el 8421) para poder tener ambas levantadas al mismo tiempo sin
> choque.
>
> **Que trae de nuevo la v2 (08-sep-2026):**
> - Fuente migrada de grano **mensual a DIARIO**
>   (`historico_diario_combined.parquet`, Fecha x Item).
> - **Margen Inicial %** y **Margen Sostenido %** (LY/TY) en la Tabla
>   de Datos -- Netships + MUMD. **ACTUALIZADO 10-sep-2026**: ahora
>   cubre 73 de 76 categorias (todo el negocio, no solo Abarrotes) --
>   ver `pull_margen_todos_deptos.py` / `_merge_margen.py`. Costo BQ
>   confirmado FIJO (~39 GB, no escala con el filtro de categoria) via
>   dry-run antes de correr; la corrida real sirvio del cache (0 GB
>   facturados). Ver `db.py::_margen_inicial_sostenido()`.
> - Costo/Precio/Utilidad Promedio de Abarrotes ahora vienen de
>   Netships (piezas recibidas) en vez de venta fisica -- ver
>   docstring de `db.py::get_metrics_table()`.
>
> **Pendiente antes de considerarla "oficial":** decidir si se
> comitea a git (incluye archivos nuevos: `_merge_margen.py`,
> `teams_config.py` local, 2 templates `.sql` nuevos) y confirmar que
> los numeros de Margen Inicial/Sostenido se validaron con Merch/
> Finanzas (ver nota de "PENDIENTE DE VALIDAR" en el docstring de
> `_margen_inicial_sostenido()`).

Variante del `historico_app` de Abarrotes
(`tablero_insights_com_abarrotes/historico_app/`) para el **negocio
completo**: los 6 equipos de E-Catman (Perecederos, Impulso, Seasonal,
Apparel, Tecnología, Salud y Bienestar) + Abarrotes + 5 categorías
"huérfanas" (76 categorías en total, mismo universo que el tablero
"Total Departamentos"), con **un solo ambiente compartido** (selector
de área/equipo dentro de la página, no N apps separadas) y **una
variante pedida por Alberto**: en vez de esconder el valor de 2025 y
solo mostrar el % de crecimiento (como hace el tab estático de
Abarrotes), aquí se ve la **línea completa de 2025 (12 meses)**
superpuesta con el **YTD real de 2026** -- para tener perspectiva de
la tendencia/estacionalidad del año pasado mes a mes.

**Actualizado 03-sep-2026:** se expandió de 72 -> 76 categorías (ya
cubre el negocio 100%, no solo 6 equipos + Abarrotes) y se agregó una
**Tabla de Datos** con métricas de negocio a corte mensual (precio
promedio, costo promedio, margen comercial % LY/TY, CR YoY, tendencia MoM,
share .com/piso) con YTD 2026 + LY 2025 completo lado a lado para el
comparable, más un **simulador de elasticidad precio-margen-volumen**
y un buscador de ítem por descripción o número -- ver secciones
correspondientes más abajo.

## Diferencias vs. el historico_app de Abarrotes (diario)

| | Abarrotes (diario) | Esta mini-app (mensual) |
|---|---|---|
| Grano (pull masivo) | Fecha x Club x Ítem | **Mes** x Ítem (**sin Club** -- ver nota abajo) |
| Cobertura | TY 2026 (Ene-hoy) vs LY 2025 mismo rango | **2025 completo (12 meses)** + YTD 2026 |
| Valor de 2025 | Oculto (solo se usa para calcular %) | **Visible** -- línea propia en la gráfica |
| Áreas | Solo Abarrotes | Todo el negocio: 6 equipos + Abarrotes + huérfanas, selector en la página |
| Categorías | 6 (hardcoded) | 76 combinadas, filtradas por área vía `teams_config.py` |
| Niveles | Categoría / Subcategoría / Ítem / Tienda-Ítem (con Club) | Categoría / Subcategoría / **Ítem** (sin Tienda-Ítem -- quitado 07-sep-2026, ver nota abajo) |
| Métricas de negocio (precio/costo/margen/utilidad) | No | **Sí** -- pestaña "Tabla de Datos", LY y TY (ver abajo) |

### Por qué no hay Club en el pull masivo (lección aprendida en vivo, nivel Tienda-Ítem ya no existe)

El primer intento SÍ metía Club en el pull masivo (paridad total con
Abarrotes). Al correrlo con las categorías combinadas x 20 meses, el
dataframe creció a varios GB y **casi agota la RAM disponible de la
máquina** (validado en vivo 01-sep-2026 -- se abortó a tiempo antes de
un crash). Abarrotes puede darse ese lujo con Club incluido porque son
solo 6 categorías; aquí son 76 (13x más). La solución: el pull masivo
se quedó SIN Club (Mes x Ítem nomás, mucho más chico).

**Actualizado 07-sep-2026 -- se quitó el nivel Tienda-Ítem:** este
nivel resolvía Club en vivo con un query a BigQuery (1 ítem a la vez,
`query_item_club_mensual_template.sql`) cada vez que el usuario lo
pedía. A petición explícita de Alberto se eliminó por completo --
**Ítem queda como el nivel más profundo**. Esto simplifica bastante la
mini-app: `db.py`/`app.py` ya NO necesitan un cliente de BigQuery en
tiempo de ejecución (el paquete `google-cloud-bigquery` se queda en
`requirements.txt` solo porque `pull_data.py` lo usa para el pull
inicial/refresh del parquet, no para servir la app).

## Por qué un solo ambiente (no N mini-apps)

Mismo principio DRY que `catman_equipos/pipeline/`: la lógica de
agregación/series/métricas es idéntica para todas las áreas, lo único
que cambia es qué categorías filtra. Un query combinado (`@cat_filter`
con las 76 categorías) + un selector de área en el frontend evita
mantener N copias de `app.py`/`db.py` casi idénticas.

## Negocio completo: 76 categorías (expandido 03-sep-2026)

A petición de Alberto ("integra todo el negocio"), esta mini-app ya no
se limita a los 6 equipos + Abarrotes (72 categorías) -- ahora cubre
las **76 categorías** completas (6 equipos + Abarrotes + 5 huérfanas:
45 Tabaco, 62 Azúcar, 70 Libros, 73 Bulk Deli, 88 Joyería), el mismo
universo que ya usa el tablero estático "Total Departamentos".

- **Dónde vive la lista de categorías:** `teams_config.all_cat_nbrs_universe()`
  (ya existía desde la Fase 2 del tablero "Total Departamentos" -- no
  se duplicó, se reusó tal cual).
- **Nueva área en el selector:** `AREAS["todo_el_negocio"]` en `db.py`
  -- aparece PRIMERO en el dropdown (es la vista por default más
  completa) y usa las 76 categorías. Las 7 áreas anteriores (6 equipos
  + Abarrotes) se conservan tal cual para poder seguir viendo cada una
  por separado.
- **Por qué NO se agregó a `teams_config.TEAMS`/`EXTRA_TEAMS`:** esos
  dos dicts alimentan `run_team_pipeline.py --all` / el `main.py` de
  las rutinas W5/W6 (los tableros estáticos diarios) -- no queremos que
  esta mini-app de PRUEBA afecte esa producción por accidente.

## Tabla de Datos: métricas de negocio a corte mensual (nuevo 03-sep-2026)

Botón "Tabla de Datos" junto a "Gráfica" -- construida **a nivel
general de cada ítem/entidad** (agregando todos los clubs, igual que
el resto de esta mini-app, NO desglosado por club). Para la entidad
elegida (categoría, subcategoría o ítem -- no aplica a Tienda-Ítem, ahí
no hay costo/precio a ese grano), muestra 12 filas (Ene..Dic) con LY
2025 completo y TY 2026 (hasta el mes actual) lado a lado para el
comparable, más un resumen YTD 2026 / Total 2025:

| Métrica | Cómo se calcula |
|---|---|
| Precio Promedio LY / TY | Venta $ del mes / piezas del mes (real, varía mes a mes) |
| Costo Promedio LY / TY | **Real por periodo desde 07-sep-2026** -- `SKU_DLY_POS.COST` (misma tabla que ya da piezas/pesos), ponderado por volumen de piezas FÍSICAS de ESE mes especifico. LY y TY ahora usan cada uno SU PROPIO costo real, no el mismo numero repetido (ver "Migración a grano diario" abajo). Fallback: si el mes no tuvo venta fisica (ej. item 100% .com ese mes), se usa el snapshot de HOY de `MDSE_INVENTORY` como ultimo recurso |
| Margen Comercial % LY / TY | (Precio Promedio − Costo Promedio) / Precio Promedio de CADA periodo -- **en %, no en $** (cambio pedido por Alberto 07-sep-2026, para poder comparar items de precio muy distinto entre si) |
| Utilidad LY / TY | Margen $ unitario x Piezas del mismo periodo (LY o TY) -- estas si se quedan en $ (es el resultado final de negocio, no una tasa comparable). Con el costo real por periodo (ver arriba), esto ya es una utilidad LY genuina, no "la utilidad que tendria HOY el mix de ventas de LY" |
| CR YoY | % crecimiento del mes vs. el mismo mes del año anterior |
| Tendencia MoM | % cambio vs. el mes anterior, encadenado (Dic-2025 → Ene-2026 funciona igual que cualquier otro mes) |
| Share .com / Piso (brick) | % de la venta $ del mes que vino de .com vs. física |

**Limitación conocida remanente (documentada a proposito, ya NO aplica
a Costo -- solo al margen agregado por Categoria/Subcategoria):** el
margen a nivel Item es confiable (item real, costo real de ese item).
A nivel Categoria/Subcategoria el margen puede seguir viendose raro
(incluso negativo) porque mezcla el precio promedio ponderado de TODOS
los items de la categoria contra su costo promedio ponderado -- items
muy distintos entre si pueden generar un "margen ciego" que no
representa ningun item real. Para lectura de margen confiable, usar
nivel **Ítem**.

## Buscador de ítem: por descripción o por número (07-sep-2026)

El campo "Buscar por descripción o # de ítem" (nivel Ítem) siempre
buscó por AMBOS criterios en un solo input (`ITEM_DESC_1 ILIKE` O
`CAST(ITEM_NBR AS VARCHAR) ILIKE`) -- no son dos buscadores separados a
propósito (DRY, un solo input/handler en vez de mantener dos casi
idénticos). Lo que se afinó: si el texto son puros dígitos (ej.
"132968"), el resultado con match EXACTO de número de ítem ahora se
ordena PRIMERO en la lista -- antes todo se ordenaba por venta $ desc,
así que un ítem de venta baja podía quedar enterrado entre docenas de
coincidencias parciales de OTROS números de ítem que también contienen
esos dígitos. Ver `db.py::get_entities()`.

También se corrigió que, al marcar el checkbox de un ítem nuevo (típico
flujo: buscar por número -> marcarlo), la "Tabla de Datos" ahora salta
automáticamente a mostrar ESE ítem -- antes se quedaba pegada en el
primer ítem que hubiera sido seleccionado antes (ej. el top-5 default
al entrar a nivel Ítem), forzando a cambiarlo a mano en el dropdown
"Entidad para la tabla". Ver `app.js::wireCheckboxes()`.

## Simulador de Elasticidad Precio-Margen-Volumen (07-sep-2026)

Debajo de la Tabla de Datos hay una tarjeta para "jugar" con un cambio
de precio/margen y ver su impacto esperado en piezas, venta $, costo $
y utilidad $ -- pedido explícito de Alberto: "identificar si afecto el
margen comercial como impacta eso en mi costo y disminución de venta
para calcular volúmenes", con el racional en piezas Y en pesos lado a
lado.

**100% client-side** (`app.js`, funciones `computeElasticity` /
`renderElasticityTable` / `seedElasticityFromEntity`) -- no dispara
queries nuevas a BigQuery ni al parquet, solo hace matemática sobre los
valores YTD 2026 (Precio Promedio, Costo Promedio, Piezas) que la
Tabla de Datos ya trajo para la entidad elegida.

**Rediseño 07-sep-2026 (pedido explicito de Alberto: "piezas y
elasticidad no deben ser parametrizables"):** Precio Actual y Costo
Promedio siguen siendo editables (para jugar con supuestos), pero:

- **Piezas Actuales ya NO es un input libre** -- es de solo lectura,
  fijo al dato real YTD 2026 de la entidad (evita que alguien escriba
  un volumen inconsistente con la venta real).

**Cambio 08-sep-2026 (pedido explicito de Alberto: "utiliza el valor
promedio mensual no acumulado YTD"):** Piezas Actuales dejo de ser el
acumulado YTD crudo (ej. 8 meses sumados si estamos en septiembre) y
ahora es el **promedio mensual** de ese YTD (`YTD_piezas / meses
transcurridos`). Precio Promedio y Costo Promedio NO cambiaron -- ya
son tasas por unidad, no se "acumulan" con los meses. Efecto: Venta $/
Costo $/Utilidad del escenario "Actual" en la tabla del simulador y en
el panel de Recuperacion de Utilidad ahora representan **un mes tipico**,
no el año-a-la-fecha completo -- evita sobrestimar el impacto (y las
piezas necesarias para recuperar utilidad) de un cambio de precio.
El % de crecimiento YoY, la Tabla de Datos y la Proyeccion del resto
del año siguen usando los valores YTD/anuales tal cual (esto solo
afecta al simulador de elasticidad). Ver `seedElasticityFromEntity()`
en `app.js`.
- **Elasticidad Precio-Demanda se eliminó como input** -- ya no hay un
  coeficiente que el usuario deba adivinar/inventar (antes el default
  -1.2 no era una elasticidad medida de verdad, solo un punto de
  partida generico). Ahora la elasticidad es **unitaria fija**: 1% de
  cambio de precio = 1% de cambio de piezas en sentido contrario.

**Fórmula (elasticidad unitaria -- Venta $ constante entre escenarios):**

```
% cambio en precio  = (Nuevo Precio - Precio Actual) / Precio Actual x 100
Venta $ Actual      = Precio Actual x Piezas Actuales (promedio mensual real, fijo)
Piezas Escenario    = Venta $ Actual / Nuevo Precio
```

Esto es matematicamente el equivalente en piezas para "llegar" a la
MISMA venta $ que ya se tenia, al nuevo precio -- por definicion de
elasticidad unitaria (-1), la Venta $ (Precio x Piezas) se mantiene
~constante entre "Actual" y "Escenario" (confirmado con QA: mismo
numero de Venta $ en ambas filas, con Piezas ajustandose para
compensar el cambio de precio).

Con eso arma dos escenarios lado a lado ("Actual (prom. mensual)" vs "Escenario"),
cada uno con Precio, Margen % (Precio-Costo)/Precio, Margen $ por
pieza, Piezas, Venta $ (Precio x Piezas), Costo Total $ (Costo x
Piezas) y Utilidad $ (Margen $/pza x Piezas) -- y un resumen en texto
con los deltas vs. el actual.

**Bug corregido 07-sep-2026 (Alberto: "no despliega resultado"):** el
modulo en realidad SI calculaba bien -- el problema era que si la
entidad elegida no tenia precio/costo YTD 2026 calculable (tipico en
Categoria/Subcategoria con "margen ciego", ver limitacion documentada
arriba), el modulo entero se ESCONDIA sin ningun aviso
(`hideElasticity()` silencioso). Parecia que "no pasaba nada" cuando
en realidad nunca se mostraba. Ahora el modulo SIEMPRE aparece si hay
una entidad elegida; si falta precio/costo, deja los campos en 0 con
un aviso amarillo explicito para llenarlos a mano. Tambien se agrego
cache-busting (`app.js?v=...`) al script en `index.html` para que los
navegadores no se queden pegados a una version vieja del JS tras cada
actualizacion.

## Botones "Todo" / "Ninguno" en el picker (07-sep-2026)

Junto al texto de arriba del picker (Categoria/Subcategoria/Item) hay
dos botones chiquitos: **Todo** (marca TODAS las entidades actualmente
filtradas -- respeta el filtro de categoria/subcategoria/busqueda
vigente, no selecciona el universo completo sin filtrar) y **Ninguno**
(borra toda la seleccion). Implementacion DRY: `renderPickerCheckboxes()`
redibuja los checkboxes a partir de `state.currentEntities` (cacheado
desde el ultimo fetch a `/api/entities`) sin volver a pegarle a la red
-- los botones son instantaneos.

## Descargar CSV de las tablas/ejercicios generados (07-sep-2026)

Pedido explicito de Alberto: "agrega un boton para descargar en csv los
ejercicios en tabla que se generen". Hay 4 botones **⬇ Descargar CSV**,
uno junto a cada tabla/ejercicio de la app:

1. **Resumen de entidades** (arriba de la grafica principal) -- Entidad,
   Total 2025, Total 2026 YTD, Crecimiento % YTD.
2. **Tabla de Datos** (junto al selector "Entidad para la tabla") --
   los 16 meses + fila YTD 2026 con todas las metricas.
3. **Simulador de Elasticidad** (junto al titulo) -- filas "Actual
   (YTD)" y "Escenario" con Precio/Margen/Piezas/Venta/Costo/Utilidad.
4. **Proyección Resto del Año** (junto al selector de metrica) -- a
   diferencia de las otras 3, esta NO lee un `<table>` del DOM (el
   forecast se dibuja como grafica) sino que arma el CSV directo desde
   `computeForecastSeries()`, incluyendo las 3 metricas juntas
   (Piezas/Venta $/Utilidad $) para no perder informacion solo por el
   filtro visual del selector.

**Implementacion DRY:** un solo helper generico `tableToCsv()` +
`triggerCsvDownload()` en `app.js` lee cualquier `<table>` por su id y
arma el CSV (con BOM UTF-8 para que Excel muestre bien los acentos, y
escapado de comillas/comas). Los 3 primeros botones reusan ese mismo
helper -- solo el forecast tiene su propia funcion `downloadForecastCsv()`
por no venir de un `<table>`. Nombre de archivo con timestamp
(`tabla_de_datos_2026-09-08-03-58-56.csv`) para no pisar descargas
previas.

## Recuperacion de Utilidad ante un descuento (07-sep-2026)

Pedido explicito de Alberto: "integra dentro del modulo de elasticidad
el recalculo de cuantas piezas mas tendriamos que vender para
recuperar la utilidad en caso de buscar un % de descuento negativo".

**Por que hace falta un panel aparte del Escenario de arriba:** bajo
elasticidad unitaria, la Venta $ se mantiene ~constante entre "Actual"
y "Escenario" (por diseno). Pero un descuento SI erosiona el Margen
$/pza (precio mas bajo, costo igual) -- así que aunque la Venta $ no se
mueva, la **Utilidad SI cae**. Este panel nuevo (`renderRecoveryPanel()`
en `app.js`) responde: ¿cuantas piezas en total (mas alla de lo que la
elasticidad ya predice) se necesitarian vender para que la Utilidad
vuelva a ser la misma que hoy, pese al margen mas chico?

**Formula:** `Piezas Necesarias = Utilidad Actual / Margen $ Unitario Nuevo`

**Solo aparece cuando el Nuevo Precio implica un descuento** (precio
menor al actual) -- con precio igual o mayor no hay margen que
recuperar, el panel se esconde solo. Dos resultados posibles:

- **Panel azul (recuperable):** si el Margen $/pza al nuevo precio
  sigue siendo positivo, muestra las piezas totales necesarias, el
  delta vs. hoy (en piezas y %), y el delta vs. lo que la elasticidad
  unitaria por si sola ya "regala" de demanda extra -- ese ultimo
  numero es el mas importante: cuanto volumen ADICIONAL de verdad hay
  que empujar (promocion, exhibicion, etc.) mas alla de la respuesta
  natural de demanda al precio mas bajo.
- **Panel rojo (imposible):** si el Margen $/pza al nuevo precio es
  cero o negativo (vendiendo a costo o perdiendo dinero por pieza),
  NINGUN volumen compensa la Utilidad -- se avisa explicito en vez de
  mostrar un numero sin sentido (division entre cero o negativo).

Validado con QA con matematica exacta (ej. Precio Actual $100, Costo
$60, Nuevo Precio $90 -10%: Utilidad Actual $56,468,000 con 1,411,700
piezas -> se necesitan 1,882,267 piezas para recuperarla con el margen
nuevo de $30/pza -- de esas, 1,568,556 ya las trae la elasticidad sola,
así que faltan 313,711 piezas MAS de esfuerzo real). **Nota:** este
ejemplo es previo al cambio de escala del 08-sep-2026 (Piezas Actuales
paso de acumulado YTD a promedio mensual) -- la formula/logica de este
panel no cambio, solo la magnitud de Piezas Actuales que recibe como
entrada (ahora un mes tipico, no el año completo a la fecha).

## Proyeccion Resto del Ano 2026 (07-sep-2026)

Debajo del Simulador de Elasticidad hay una tarjeta que proyecta los
meses que faltan del año (ej. Oct-Nov-Dic si hoy es septiembre) --
pedido explicito de Alberto: "grafica que estime los meses restantes
del año de acuerdo a tendencia LY y/o TY con el nuevo precio
propuesto". Selector de metrica (Piezas / Venta $ / Utilidad $,
default Utilidad $ -- la mas relevante para decidir un cambio de
precio, ya que Venta $ se mantiene ~constante por diseno de la
elasticidad unitaria, ver arriba).

**100% client-side** (`computeForecastSeries()` / `renderForecastChart()`
en `app.js`) -- reusa `entity.rows` (ya trae LY y TY mes a mes, sin
fetch nuevo) mas los campos del simulador de elasticidad de arriba.
Metodologia:

1. **Tendencia TY:** ratio de piezas TY/LY de los meses YA transcurridos
   de 2026 (ej. si van 8 meses, compara piezas Ene-Ago 2026 vs Ene-Ago
   2025).
2. **Proyeccion sin cambio de precio:** aplica ese ratio a los meses LY
   que FALTAN del año (mantiene la tendencia observada, sin tocar
   precio).
3. **Proyeccion con Nuevo Precio Propuesto:** aplica ADEMAS el factor
   de elasticidad unitaria del simulador (Piezas Escenario / Piezas
   Actual) a la proyeccion anterior -- si subes el precio, las piezas
   proyectadas bajan en la misma proporcion.

La grafica se recalcula EN VIVO cada vez que cambias "Nuevo Precio
Propuesto" o "% Cambio de Precio" en el simulador de arriba (mismo
handler `computeElasticity()` dispara `renderForecastChart()`) --
confirmado con QA: cambiar el precio +15% actualiza las 3 barras/lineas
de la proyeccion sin recargar la pagina.

## Dependencias

Todas viven en `requirements.txt` y se instalan solas al correr
`INICIAR_MINI_APP.bat` (via `uv pip install -r requirements.txt`) --
no hace falta instalarlas a mano:

| Paquete | Para que se usa |
|---|---|
| `fastapi` | Servidor web de la mini-app (endpoints `/api/*`) |
| `uvicorn` | Corre el servidor FastAPI (`uvicorn app:app --port 8422`, v2) |
| `duckdb` | Motor de consultas SQL en memoria sobre el `.parquet` local -- responde los 4 niveles (Categoria/Subcategoria/Item) sin volver a tocar BigQuery |
| `pandas` | Manipulacion de datos en `pull_data.py`/`db.py` |
| `google-cloud-bigquery` | Cliente para el pull inicial de datos (`pull_data.py`) contra `wmt-intl-cons-mx-users` |
| `google-cloud-bigquery-storage` | Acelera la descarga de BigQuery 5-10x (sin el, cae al REST endpoint, mucho mas lento) -- ver seccion "Refrescar los datos" |
| `db-dtypes` | Tipos de columna que BigQuery devuelve (fechas/decimales) legibles por pandas |
| `pyarrow` | Lectura/escritura del `.parquet` (formato de `historico_diario_combined.parquet`) |

Requisitos fuera de Python (el `.bat` los valida y avisa si faltan):

- **`uv`** en el PATH (instalado junto con Code Puppy) -- crea el venv
  dedicado de esta mini-app e instala lo de arriba.
- **VPN de Walmart o Eagle WiFi** -- el indice de pip
  (`pypi.ci.artifacts.walmart.com`) solo responde con eso conectado.
- **`gcloud` autenticado** contra `wmt-intl-cons-mx-users` -- solo
  hace falta para el pull inicial/refresh (`pull_data.py`); el resto
  de la app (incluyendo Item, el nivel mas profundo desde 07-sep-2026)
  corre 100% local contra el `.parquet` sin volver a tocar BigQuery.

## Cómo correrla

Doble-click a `INICIAR_MINI_APP.bat` (crea su propio venv, instala
dependencias, descarga datos si hace falta, y abre el navegador solo en
http://127.0.0.1:8422). Elige tu área en el selector de la parte de
arriba de la página (Todo el Negocio por default).

### Compartir esta app con alguien que no tiene nada instalado (03-sep-2026)

El `.bat` es **autosuficiente** -- no asume que la laptop destino ya
tiene `uv`/Python/dependencias. Antes de levantar el servidor valida
(y arregla solo) en este orden:

1. **`uv`** -- si no está, lo instala solo (prueba `winget`, luego el
   instalador oficial de astral.sh, luego lo mismo vía proxy
   corporativo de Walmart). `uv` de paso resuelve Python -- no hace
   falta instalarlo aparte.
2. **Conectividad a la red de Walmart** -- revisa que se alcance el
   mirror de pip antes de intentar instalar nada (si no hay VPN/Eagle
   WiFi, avisa claro en vez de tirar una pared de errores de pip).
3. Venv + dependencias (como antes).
4. **Datos (`historico_diario_combined.parquet`)** -- si falta y la
   persona no tiene `gcloud` (o sea, no tiene forma de generarlo desde
   BigQuery), el `.bat` avisa que hay que pedirle el archivo al dueño
   de los datos en vez de intentar un pull que va a fallar sin
   credenciales.
5. **Servidor ya corriendo** -- si alguien le da doble-click dos veces
   (o ya lo tenía abierto), no relanza uvicorn -- solo abre el
   navegador. Evita el crash de "puerto ocupado".

**Qué mandar:** la carpeta completa `historico_app/` **incluyendo**
`historico_diario_combined.parquet` (así la otra persona no necesita
acceso a BigQuery para nada -- el .bat le crea su propio venv la
primera vez que lo corre). No hace falta mandar `.venv/` -- se genera
solo y es específico de cada máquina. Requiere que la laptop destino
tenga VPN de Walmart o Eagle WiFi (para bajar las dependencias
Python) -- no requiere permisos de administrador.

Manual, paso a paso:
```
cd catman_equipos\historico_app
uv venv
uv pip install -r requirements.txt --index-url https://pypi.ci.artifacts.walmart.com/artifactory/api/pypi/external-pypi/simple --allow-insecure-host pypi.ci.artifacts.walmart.com
.venv\Scripts\python.exe pull_data.py
.venv\Scripts\python.exe -m uvicorn app:app --port 8422
```

## Refrescar los datos

```
.venv\Scripts\python.exe pull_data.py
```
(borra primero `historico_diario_combined.parquet` si ya existe --
el script no sobreescribe por accidente, hay que borrarlo a mano para
forzar un refresh).

## Rutina semanal automatica (10-sep-2026, pedido explicito de Alberto)

Para que el `.zip` compartible nunca se quede viejo, hay una tarea de
Windows Task Scheduler -- **`MiniAppV2RefreshViernes10AM`** -- que
corre `refresh_and_package.py` todos los **viernes a las 10:00 AM**.

**Que hace, en orden, con staging atomico (nada en vivo se toca si
algo falla a medio camino):**
1. `pull_data.py` -> parquet base fresco (76 categorias, sin margen).
2. `pull_margen_todos_deptos.py` -> CSV de margen fresco (76 categorias).
3. `_merge_margen.py::merge()` -> pega margen sobre la base.
4. Guardrails: valida que salgan >= 60 categorias con margen y que el
   numero de filas no cambie -- si algo se ve raro, aborta SIN tocar
   el parquet/zip en vivo.
5. Reemplaza `historico_diario_combined.parquet` (con backup previo
   en `.parquet.bak`) y reconstruye `historico_app_v2_para_compartir.zip`
   con `package_zip.py`.

**Costo real de BigQuery aceptado explicitamente por Alberto
(10-sep-2026), cada viernes, para siempre:** ~14.66 GB (base, escala
con dias) + ~39 GB (margen, costo FIJO sin importar rango de fechas
ni categorias) = **~54 GB/semana (~216 GB/mes)**. Ver
`pull_margen_todos_deptos.py` para el detalle del dry-run que confirmo
el costo fijo.

**OJO:** si `mini_app v2` esta corriendo (servidor en el puerto 8422)
cuando la tarea dispara, DuckDB puede tener el `.parquet` abierto y el
reemplazo del archivo puede fallar en Windows -- la rutina detecta el
servidor corriendo y deja una advertencia en el log, pero no lo cierra
solo. Cierra el servidor antes de las 10am los viernes si sabes que
lo vas a dejar corriendo.

**Misma limitacion documentada para las demas rutinas de este repo**
(W3/W6/W7): `LogonType` es "Solo interactivo" (no se puede cambiar a
S4U sin permisos de administrador en esta maquina) -- requiere sesion
de Windows iniciada a las 10am los viernes (bloquear con Win+L esta
bien, cerrar sesion NO).

Gestion manual:
```
cd historico_app_v2
.venv\Scripts\python.exe setup_scheduler.py query    REM ver estado
.venv\Scripts\python.exe setup_scheduler.py run      REM forzar una corrida ahora
.venv\Scripts\python.exe setup_scheduler.py delete   REM desactivar la automatizacion
.venv\Scripts\python.exe refresh_and_package.py      REM correr el pipeline a mano, sin Task Scheduler
.venv\Scripts\python.exe package_zip.py               REM solo reempaquetar el zip, sin tocar BigQuery
```

Corre `query_diario_raw_template.sql` **una sola vez** (2025-01-01 ->
ayer, las 76 categorias del negocio completo combinadas via
`@cat_filter`, mas el costo/precio real de `SKU_DLY_POS.COST`/
`SELL_PRICE` y el join de respaldo contra `MDSE_INVENTORY`) y guarda
`historico_diario_combined.parquet`.

## Migracion a grano diario + costo real (07-sep-2026)

Pedido explicito de Alberto: "migremos la informacion a venta diaria
no mensual... considera 2025 y 2026 para poder calcular las metricas
LY de margen y utilidad". Dos cambios que se hicieron JUNTOS porque
comparten el mismo query nuevo:

1. **Grano diario:** `query_diario_raw_template.sql` reemplaza a
   `query_mensual_raw_template.sql` (borrado) -- ya NO colapsa a mes
   DENTRO de BigQuery, se queda a Fecha x Item con Anio/Mes/Dia como
   columnas normales. `db.py` sigue agregando a Anio/Mes en DuckDB
   exactamente igual que antes (mismo SQL de agregacion, sin cambios)
   -- lo unico que cambio es que la FUENTE ya no pierde el dia exacto.
2. **Costo/Precio real por semana:** se descubrio (via
   `INFORMATION_SCHEMA.COLUMNS`, sin gastar nada) que
   `wmt-edw-prod.MX_WC_VM.SKU_DLY_POS` -- la MISMA tabla que ya usamos
   para piezas/pesos -- trae las columnas `COST` y `SELL_PRICE`, un
   valor unico por STORE_NBR x ITEM_NBR x WM_YR_WK (constante toda la
   semana, confirmado antes de usarlo). Esto reemplaza el snapshot de
   HOY de `MDSE_INVENTORY` como fuente PRIMARIA de costo -- ahora
   Margen/Utilidad LY usan el costo REAL que tenia el item en 2025,
   no el costo de hoy aplicado retroactivamente (`MDSE_INVENTORY` se
   queda como fallback para meses sin venta fisica, ver tabla de
   metricas arriba).

**Validado antes de comprometer el rango completo** (mismo habito de
"prueba barata primero" de siempre en este repo): query de 3
dias/4 categorias corrido de verdad (0.455 GiB) para confirmar que
`Costo_x_Pzas_Fisico / Venta_Pzas_Fisico` da numeros de costo unitario
razonables (comparados contra el snapshot de `MDSE_INVENTORY`,
diferencias de centavos a unos pesos, sin saltos de orden de magnitud
que delataran un error de unidades).

**Costo BigQuery real de la corrida del 07-sep-2026 (76 categorias,
grano diario + COST/SELL_PRICE):** **14.66 GB facturados** -- mejor
que el estimado previo (~17-18 GB, proyectado desde un dry-run
comparativo que mostro +14% de bytes al agregar COST/SELL_PRICE sobre
la version mensual sin esas columnas, ~15-16 GB). Resultado:
**6,397,248 filas**, 37,643 items distintos, 76 categorias, **614 dias
distintos** (2025-01-01 -> 2026-09-06). El .parquet resultante crecio
de 9.1 MB (version mensual) a **224 MB** (~10-20x mas filas, como se
esperaba) -- sigue siendo ordenes de magnitud mas chico que el intento
fallido con Club a nivel Tienda-Item (ver arriba).

**Costo BigQuery de la corrida anterior (03-sep-2026, version
mensual, ya reemplazada):** 12.76 GB facturados, 349,601 filas, 21
meses -- referencia historica, ya no aplica (el archivo y el query de
esa version se borraron).

No es gratis -- no lo corras por rutina automatica sin pensarlo.
**Requiere el paquete `google-cloud-bigquery-storage`** (ya en
`requirements.txt`) -- sin el, la descarga cae al REST endpoint y
puede tardar 5-10x mas.

La Tabla de Datos NO dispara BigQuery -- se calcula 100% del parquet
local. El nivel Tienda-Item (que si disparaba un query en vivo por
click) se elimino por completo el 07-sep-2026 -- Item es ahora el
nivel mas profundo.

## Estado: PRUEBA, no producción

- **ACTUALIZADO 10-sep-2026:** SI hay una tarea de Windows Task
  Scheduler -- `MiniAppV2RefreshViernes10AM`, viernes 10am -- pero
  SOLO refresca datos + reempaqueta el zip para compartir, ver seccion
  "Rutina semanal automatica" arriba. El servidor en si sigue siendo
  manual (`INICIAR_MINI_APP.bat`), no hay tarea que lo levante solo.
- No está enlazada al pipeline de `catman_equipos/pipeline/` (los
  tableros estáticos con FCST de septiembre) ni a
  `rutinas/W5_Tableros_Equipos_Ecatman/` / `rutinas/W6_.../` -- son
  cosas independientes.
- `historico_diario_combined.parquet` es un snapshot -- correr
  `pull_data.py` de nuevo (tras borrar el archivo) para refrescar.
- Publicar en Puppy Pages no aplica aquí (Puppy Pages es para HTML
  estático, esto es una app con servidor vivo -- cada quien la corre
  en su máquina con `INICIAR_MINI_APP.bat`).
- Antes de volver a correr `pull_data.py`, verifica que no haya un
  servidor de esta misma app ya corriendo (bloquea `.venv\Scripts\
  python.exe` en Windows y falla `uv venv --clear`) -- cierra la
  ventana de `INICIAR_MINI_APP.bat` o mata el proceso primero.
