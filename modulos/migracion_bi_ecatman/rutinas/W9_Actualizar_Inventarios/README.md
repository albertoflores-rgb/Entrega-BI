# W9 — Actualización de reportes de inventarios

Rutina diaria que abre Excel en una instancia invisible, actualiza conexiones,
PivotCaches y tablas dinámicas, guarda el libro operativo de OneDrive y cierra
Excel. No necesita que Code Puppy quede abierto.

## Archivo actualizado

- `Inventarios x Item.xlsx`

Es la única salida productiva de W9. `Inventarios x Item dinamico.xlsx` queda
fuera de la rutina y no debe usarse como salida de inventarios.

`Detalle Inventarios.xlsx` queda fuera del alcance para evitar sus conexiones
SharePoint antiguas y reducir bloqueos de Excel COM.

## Descarga DSV

Antes de abrir Excel, W9 descarga el inventario concentrado desde el portal
DSV usando Edge + Playwright y una sesión persistente local:

```text
https://samsdsv.com/dsv-web/sesiones/comprador/inventarios/inventariosComprador
```

El archivo se guarda como `inventario_dsv_concentrado.csv` en:

```text
C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Inventarios\DSV
```

La primera ejecución abre Edge para iniciar sesión manualmente. La sesión se
conserva en `.dsv_edge_profile/` (fuera de Git y sin credenciales escritas por
la rutina). Las ejecuciones siguientes reutilizan esa sesión.

## Prueba del reemplazo plano

`build_inventario_plano_test.py` genera `Inventario_Plano_PRUEBA.xlsx` sin
modificar `Inventarios x Item.xlsx`. Ejecuta la misma consulta BQ de EFI,
cruza el snapshot DSV y agrega campos de promoción/precio de los históricos
locales por `Item_Nbr`. El libro contiene `Inventario Plano`, `DSV` y
`Metadatos`; se valida allí antes de conectar el resultado al flujo diario.

```bat
..\W10_Seguimiento_Disponibilidad\.venv\Scripts\python.exe build_inventario_plano_test.py
```

La sustitución productiva queda deliberadamente fuera de este paso.

## Plantilla de producción y formato

La tarea `run_daily_inventario_plano.py` usa el archivo existente
`Inventarios x Item.xlsx` como plantilla. Solo reemplaza los valores de los
campos de `Inventario Plano` y los datos de `DSV`; no crea hojas ni reconstruye
el libro. La rutina publica únicamente `Inventarios x Item.xlsx`; ya no copia
la salida productiva. Por eso se conservan los formatos por campo, colores de encabezados,
celdas combinadas, anchos, filtros y demás diseño editado por el usuario.

## Históricos de precio y promociones vigentes

W9 toma el archivo más reciente de cada carpeta de históricos y actualiza los
campos `Historico_*` del apartado actual de `Inventario Plano`, sin mover ni
reconstruir la hoja WS. Antes de cruzar cada registro, la rutina filtra por:

- estatus activo/vigente;
- fecha de inicio menor o igual al día de corrida;
- fecha de fin mayor o igual al día de corrida.

Los registros vencidos, cancelados o inactivos no contaminan los campos de
promoción/precio. Si una fuente sólo trae un snapshot de precio y no contiene
estatus ni fechas, se conserva porque no es posible clasificarla como vencida.

## Cruce Delivery Types

W9 cruza `Inventarios/Delivery Types.xlsx` por `Item_Nbr` y escribe sobre los encabezados existentes de `Inventario Plano`:

- `Tipos de Entrega`
- `Principal taxonomy`
- `Estatus eCommerce`
- `Revisión reglas delivery`

Los registros sin coincidencia quedan vacíos y la corrida registra la cantidad de filas fuente y coincidencias. Para corregir el archivo productivo actual se puede ejecutar:

```bat
.venv\Scripts\python.exe fix_delivery_types_today.py
```

El script genera primero un backup fechado en `backups/` y publica el cambio mediante un temporal.

## Cruce y auditoría de catálogo

Antes de reconstruir `Inventario Plano`, W9 cruza los ítems contra los CSV
locales de `C:\Users\a0f07dn\OneDrive - Walmart Inc\Sam´s\E-Catman\Catálogos BQ`:

- `Catalogo_Categorias.csv`: categoría, subcategoría y llave `Cat_SubCat`.
- `Catalogo_CatID.csv`: descripción de categoría y `CATID`.
- `Catalogo_Cat_Compradores.csv`: comprador, dirección, división y descripción.

Solo se llenan valores vacíos; los datos existentes de BQ no se sobrescriben.
Cada corrida genera `Inventarios\auditoria_catalogo_w9.csv`, con el detalle de
faltantes antes/después y la fuente que resolvió cada campo. Si faltan archivos
o atributos después del cruce, la corrida no se marca como fallida: queda
registrado como `PENDIENTE` para revisión de catálogo.

## Orquestación diaria de tableros

Después de publicar correctamente `Inventarios x Item.xlsx`, W9 ejecuta
`rutinas/W6_Tableros_Ecatman_Consolidado/main.py` con el venv dedicado de W6.
Así la misma corrida diaria reconstruye los seis tableros E-Catman y Abarrotes
con las plantillas vigentes. W6 mantiene fuera de alcance Total Departamentos.

Variables de emergencia:

- `W9_SKIP_W6=1`: omite W6 sin cambiar el código.
- `W9_W6_TIMEOUT_SECONDS`: timeout de W6; por defecto 1800 segundos.

Si W6 falla, W9 deja el inventario ya publicado, registra el error y devuelve
código distinto de cero para que el scheduler lo detecte.

## Horario

La nueva salida plana se programa con `InventarioPlanoInsights0600AM`, todos
los días a las 06:00 AM. Genera `Inventario Plano Insights.xlsx` mediante
consulta BQ + DSV + históricos recientes y publica por reemplazo atómico; si
falla, conserva el último archivo exitoso. Tiene timeout de 35 minutos.

La tarea antigua `InventariosEcatman600AM` se conserva como rollback y no se
modifica. La sesión de Windows requiere acceso a VPN/Eagle WiFi, OneDrive y
DSV.

## Instalación inicial

```powershell
uv venv
uv pip install -r requirements.txt --index-url https://pypi.ci.artifacts.walmart.com/artifactory/api/pypi/external-pypi/simple --allow-insecure-host pypi.ci.artifacts.walmart.com
.venv\Scripts\python.exe setup_scheduler.py install
```

Para validar la nueva tarea: `setup_scheduler_plano.py query`. Para correrla
bajo demanda: `setup_scheduler_plano.py run`.
La rutina intenta reparar automáticamente los enlaces externos a copias
locales de `Directorio Sams 181225.xlsx` y `catalogos Sams.xlsx` cuando están
disponibles. Si Excel no tiene instalado el proveedor Power Query
`Microsoft.Mashup.OleDb.1`, o la fuente SharePoint no está accesible, deja el
libro guardado con sus datos existentes y devuelve error en el log; no finge
que el refresco fue exitoso.

