# Módulo de migración BI — Inventarios, Tableros e Histórico V2

Este módulo contiene el material portable para que el equipo BI pueda instalar,
operar y mantener tres flujos relacionados:

1. **W9 — Actualización de inventarios** (`rutinas/W9_Actualizar_Inventarios/`).
2. **W6 — Construcción de tableros Insights** (`rutinas/W6_Tableros_Ecatman_Consolidado/`, `catman_equipos/` y `tablero_insights_com_abarrotes/`).
3. **Mini-app Histórico V2** (`historico_app_v2/`).

La documentación de sesión está en `docs/`. Existe en Markdown y texto plano.

## Qué incluye

- Código Python de las rutinas.
- Templates SQL y queries parametrizados.
- Templates HTML/JavaScript necesarios para construir los tableros y la app.
- `requirements.txt` de cada runtime.
- Configuraciones de ejemplo, sin rutas personales ni credenciales.
- README operativos y checklists de aceptación.
- Definición de schedulers y comandos de ejecución.

## Qué NO incluye

Por diseño este módulo no versiona:

- CSV, JSON, Parquet, XLSX o HTML con datos productivos.
- Backups, logs, cachés ni resultados de BigQuery.
- Perfiles persistentes de Edge/Playwright.
- `config.json` local ni credenciales.
- `*.venv`, `__pycache__` o archivos temporales.

Cada equipo debe conectar sus propias fuentes autorizadas y generar sus outputs
localmente. Así evitamos convertir GitHub en una bodega de datos con patas.

## Importante: qué debe revisar cada equipo antes de ejecutar

Este repositorio entrega el código y el contrato de operación, pero **no
contiene todos los inputs que el código consulta**. Antes de instalar o activar
un scheduler, el equipo debe revisar los archivos y fuentes de esta matriz.
No se debe ejecutar una rutina a ciegas solo porque el Python arranca; eso sería
confundir "corrió" con "actualizó datos correctos".

### W9 — archivos y fuentes externas

| Fuente | Dónde se consulta | Qué debe revisar BI |
|---|---|---|
| `Inventarios x Item.xlsx` | Ruta `base_dir/Inventarios` definida en `config.json` | Es la plantilla productiva. Verificar hojas, encabezados y backup antes de permitir escritura. |
| `Delivery Types.xlsx` | Carpeta local `Inventarios` | Confirmar columnas, fecha/corte y llave `Item_Nbr`; validar número de coincidencias. |
| Export DSV | Portal `samsdsv.com` y carpeta `base_dir/DSV` | Confirmar sesión autorizada, fecha del snapshot, encoding y que la llave sea `UPC` ↔ `Item_Nbr`. |
| Históricos de promociones/precios | Carpetas de históricos bajo OneDrive/E-Catman | Revisar el archivo más reciente, vigencia, estatus y fechas. No mezclar snapshots vencidos. |
| Catálogos BQ locales | `Catálogos BQ/Catalogo_Categorias.csv`, `Catalogo_CatID.csv`, `Catalogo_Cat_Compradores.csv` y Center Points | Validar fecha, encabezados y cobertura. Los cruces completan vacíos; no deben sobrescribir datos válidos. |
| Enlaces Excel | `Directorio Sams 181225.xlsx` y `catalogos Sams.xlsx` | Confirmar que existan copias locales y que Excel pueda abrirlas. SharePoint antiguo puede bloquear COM. |

Queries y scripts relacionados: `ims_inventario_por_item.sql`,
`query_inventario_plano_muestra.sql`, `main.py`, `download_dsv.py`,
`merge_dsv_inventory.py`, `catalog_enrichment.py` y `delivery_types.py`.

### W6 — archivos y fuentes externas

| Fuente | Dónde se consulta | Qué debe revisar BI |
|---|---|---|
| Ventas e inventario BQ | Tablas referenciadas en `catman_equipos/query_item_total_template.sql` y `tablero_insights_com_abarrotes/query_item_total_abarrotes.sql` | Permisos, proyecto de billing, fecha de corte, categorías y bytes procesados. |
| Configuración de equipos | `catman_equipos/teams_config.py` | Es la única fuente de categorías, nombres y owners. No duplicar listas en otros scripts. |
| Forecast/FCST | XLSX local de OneDrive, leído por los finalizers | Confirmar archivo vigente, hoja por equipo y columna target. Si falta, el tablero no representa forecast real. |
| Históricos de promos | XLSX de promociones vigentes e históricos locales | Revisar mes, estatus y vigencia antes del cruce. |
| Parrillas/carruseles | Archivos locales y snapshot validado del sitio | Confirmar que corresponden al corte actual; no tratar una captura vieja como inventario vivo. |
| Adobe/impresiones | SQL y snapshot opcional documentados en el pipeline | Revisar costo y fecha. No reactivar el query legado de alto costo sin aprobación. |
| Outputs intermedios | `raw`, `merged`, `explorer`, JSON y HTML generados localmente | Validar filas, categorías, fecha y semáforos antes de publicar. Nunca reutilizar un output viejo sin confirmar su corte. |

El layout relativo es obligatorio: W6 resuelve `catman_equipos/`,
`tablero_insights_com_abarrotes/` y `rutinas/` desde la raíz del módulo.
Revisar también `rutinas/W6_Tableros_Ecatman_Consolidado/README.md` y el
README de Abarrotes antes de activar el scheduler.

### Histórico V2 — archivos y fuentes externas

| Fuente | Dónde se consulta | Qué debe revisar BI |
|---|---|---|
| Venta física | `wmt-edw-prod.MX_WC_VM.SKU_DLY_POS` | Grano semanal, multiplicadores de calendario, costo/precio históricos y rango de fechas. |
| Venta `.com` | `wmt-mx-dl-controlledmgzn-prod.ecom.Sams_Ventas` | Fecha completa, cantidades positivas, `ITEM_NBR` y permisos del proyecto. |
| Calendario | `wmt-edw-prod.MX_WM_VM.CALENDAR_DAY` | Mapeo `WM_YR_WK` → fecha y cobertura del periodo. |
| Dimensiones | `wmt-edw-prod.MX_WC_VM.ITEM_DESC` y `Black_Bird.Catalogo_Cat_Subcat` | Cobertura de ítems, categorías y subcategorías. |
| Fallback de costo | `wmt-edw-prod.MX_WC_VM.MDSE_INVENTORY` | Se usa solo cuando no existe venta física; no reemplazar el costo histórico sin validación. |
| Margen inicial | `wmt-edw-prod.MX_WC_VM.WEEKLY_STORE_SHIPS` | Confirmar semántica de `SELL_PRICE` como proxy de retail Netships. |
| Margen sostenido | `wmt-edw-prod.MX_WC_VM.SKU_TY_DLY_MUMD` | Revisar arrays MD/MU y clasificación de `EVENT_ID`. |
| Estado del snapshot | `historico_diario_combined.parquet` | Debe generarse localmente; revisar fecha máxima, filas e integridad antes de reemplazarlo. |

Los SQL fuente están en `historico_app_v2/query_diario_raw_template.sql` y
`query_margen_inicial_sostenido_diario_template.sql`. La app no debe consultar
BigQuery por cada filtro de usuario: filtra localmente el snapshot, salvo los
casos explícitamente documentados en `db.py`.

## Qué se dejó fuera y cómo debe reconstruirse

| Excluido del repositorio | Motivo | Acción del equipo |
|---|---|---|
| CSV, JSON, Parquet y XLSX | Son datos de negocio, snapshots o salidas de una fecha específica | Obtenerlos desde las fuentes autorizadas y generar el corte local. |
| HTML finales | Contienen datos embebidos y pueden pesar mucho | Ejecutar los builders; revisar el HTML antes de compartirlo. |
| Backups y logs | Son estado de una máquina/corrida, no código portable | Crear carpeta local y conservarlos según política operativa. |
| `config.json` | Contiene rutas internas de cada usuario | Copiar el `config.example.json`, editarlo localmente y no subirlo. |
| Perfil DSV/Edge | Puede contener sesión autenticada | Crear sesión propia en el equipo autorizado; nunca copiar perfiles. |
| `.venv`, `__pycache__` y temporales | Son artefactos reproducibles | Crear el entorno con `uv` usando el `requirements.txt` de la rutina. |
| OneDrive, SharePoint, DSV y ADC | Son accesos de infraestructura, no archivos distribuibles | Solicitar permisos y validar conectividad antes de ejecutar. |

**Regla de oro:** un archivo excluido no es un archivo innecesario. Puede ser un
input obligatorio, un output esperado o un dato sensible. BI debe identificarlo,
validar su dueño, fecha de corte, formato, permisos y ruta local antes de correr.

## Instalación recomendada

### 1. Clonar

```cmd
git clone https://github.com/albertoflores-rgb/Entrega-BI.git
cd Entrega-BI\modulos\migracion_bi_ecatman
```

### 2. Preparar W9

```cmd
cd rutinas\W9_Actualizar_Inventarios
copy config.example.json config.json
notepad config.json
uv venv
uv pip install -r requirements.txt --index-url https://pypi.ci.artifacts.walmart.com/artifactory/api/pypi/external-pypi/simple --allow-insecure-host pypi.ci.artifacts.walmart.com
.venv\Scripts\python.exe main.py
```

Editar `config.json` con las rutas locales de E-Catman. No subir esa copia al
repositorio. Para DSV, la primera ejecución requiere iniciar sesión manualmente;
la rutina reutiliza la sesión local autorizada.

### 3. Preparar W6

W6 necesita el mismo layout relativo del módulo: `catman_equipos`,
`tablero_insights_com_abarrotes` y `rutinas` al mismo nivel. Crear un venv propio
en W6 y otro en W4 si el subpipeline de Abarrotes está habilitado.

```cmd
cd rutinas\W6_Tableros_Ecatman_Consolidado
uv venv
uv pip install -r requirements.txt --index-url https://pypi.ci.artifacts.walmart.com/artifactory/api/pypi/external-pypi/simple --allow-insecure-host pypi.ci.artifacts.walmart.com
.venv\Scripts\python.exe setup_scheduler.py query
.venv\Scripts\python.exe setup_scheduler.py run
```

El query combinado exige permisos de BigQuery y proyecto de billing explícito.
Revisar el README de W6 antes de activar Task Scheduler. No reactivar W4/W5
antiguos en paralelo.

### 4. Preparar Histórico V2

```cmd
cd historico_app_v2
uv venv
uv pip install -r requirements.txt --index-url https://pypi.ci.artifacts.walmart.com/artifactory/api/pypi/external-pypi/simple --allow-insecure-host pypi.ci.artifacts.walmart.com
.venv\Scripts\python.exe pull_data.py
.venv\Scripts\python.exe refresh_and_package.py
.\INICIAR_MINI_APP.bat
```

La descarga histórica y la de margen tienen costos BQ documentados. Primero
hacer una corrida controlada y confirmar cobertura antes de registrar el
scheduler semanal.

## Fuentes y permisos

- Proyecto de ejecución BQ: `wmt-intl-cons-mx-users`.
- Ventas/inventarios financieros: AD group `gcp-prod-mx-fin-sales-dl-rpt-reader`.
- VPN Walmart o Eagle WiFi para fuentes internas/DSV.
- OneDrive/E-Catman y Excel de escritorio para W9.
- Sesión Windows iniciada para tareas programadas con `InteractiveToken`.

## Orden de dependencia

```text
W9 inventario
   └── inventario publicado
         └── W6 tableros Insights

Histórico V2
   ├── query diario base
   └── query margen inicial/sostenido
         └── merge atómico → Parquet → app/ZIP
```

## Documentación de sesión

- `docs/00_ENTREGA_BI.md` / `.txt`
- `docs/01_SESION_W9_Inventarios.md` / `.txt`
- `docs/02_SESION_W6_Tableros.md` / `.txt`
- `docs/03_SESION_Historico_App_V2.md` / `.txt`

## Regla de mantenimiento

Cualquier cambio de query debe incluir:

1. Explicación del grano y las llaves.
2. Costo esperado o resultado de dry-run.
3. Prueba con rango corto.
4. Validación de filas, categorías y fechas.
5. Actualización del README/changelog correspondiente.
6. No incluir datos reales ni secretos en el commit.
