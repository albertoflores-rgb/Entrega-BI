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
