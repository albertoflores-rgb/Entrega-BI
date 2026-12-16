# CHANGELOG — W9 Actualización de inventarios

## 2026-12-07 — Cruce Delivery Types

- W9 integra `Inventarios/Delivery Types.xlsx` por `Item_Nbr` durante la reconstrucción diaria.
- Se pueblan los encabezados existentes `Tipos de Entrega`, `Principal taxonomy`, `Estatus eCommerce` y `Revisión reglas delivery`.
- La corrección del libro productivo de hoy conserva un backup fechado y valida coincidencias/valores no vacíos.

## 2026-11-30 — Validación de precios en sitio

- W9 garantiza la presencia de las siete columnas de validación de sitio en `Inventario Plano`, aunque la plantilla productiva no las tenga todavía.
- Los valores existentes se conservan por `Item_Nbr` durante la reconstrucción openpyxl.
- La salida registra el número de columnas de validación y celdas no vacías para evitar publicar una corrida que haya perdido la revisión de sitio.

## 2026-11-28

- W9 ahora preserva y reconstruye las columnas de validación de sitio por `Item_Nbr`, no por posición de fila.
- Las columnas `Validación precio sitio`, `Precio en sitio`, `Liga sitio`, `Visible en sitio`, `Disponibilidad sitio`, `Resultado lectura sitio` y `Notas validación sitio` quedan fuera de los campos administrados por W9.
- Al reconstruir el inventario, W9 captura los resultados existentes, ejecuta la actualización normal y vuelve a escribirlos sobre el nuevo orden de artículos; los ítems nuevos quedan sin validación hasta una corrida posterior.
- Agregada prueba seca con dos artículos reordenados: los resultados conservaron su correspondencia por `Item_Nbr` sin modificar el archivo productivo.

## 2026-11-27

- Corregida la reconstrucción cuando la columna contractual de categoría (F) queda sin encabezado en `Inventarios x Item.xlsx`.
- W9 restaura el encabezado `Cat_Nbr` antes de identificar los campos administrados y vuelve a poblar sus valores desde la consulta de inventario.
- Regeneración validada: 234,996 filas; `Inventario Plano` contiene `Cat_Nbr` en F2 y valores de categoría en las filas de datos.

## 2026-11-25 — Orquestación W9 → W6

- Después de publicar el inventario plano, W9 ejecuta W6 con su venv dedicado para reconstruir diariamente los tableros Insights vigentes.
- W6 se ejecuta con timeout de 30 minutos; `W9_SKIP_W6=1` permite una corrida de emergencia sólo de inventario.
- Si W6 falla, W9 conserva el inventario publicado pero devuelve error para que el scheduler lo detecte.

## 2026-11-25

- Agregada prevalidación obligatoria de históricos de precio: antes de consultar BQ y reconstruir el inventario, W9 identifica el último XLSX por carpeta, verifica que exista y que Excel pueda abrirlo. Si la descarga está incompleta o corrupta, la corrida se detiene sin publicar.

## 2026-11-24

- Corregida la consulta EFI para conservar items con venta `.com` aunque no tengan fila vigente en `MDSE_INVENTORY`, usando `FULL OUTER JOIN` entre inventario y venta.
- El filtro de `Catalogo_Clubes` ahora conserva clubes sin clasificación (`NULL`) y evita convertir accidentalmente el `LEFT JOIN` en `INNER JOIN`.
- Caso validado: el item `981057543` estaba presente en fuentes operativas/ventas, pero era descartado antes de construir `Inventario Plano`.
- Corregido el cruce de apuestas para detectar encabezados compuestos de estatus/vigencia y publicar también `Historico_*` de estatus, fecha inicial y fecha final; antes sólo se seleccionaban columnas con tokens de precio/promoción.
- W9 ahora identifica columnas administradas a partir de los campos realmente presentes en las fuentes y sólo limpia/escribe esas columnas. Los campos adicionales agregados por el usuario a la plantilla `Inventarios x Item.xlsx` se conservan intactos hasta contar con un mapeo explícito.

## 2026-11-23

- La construcción de la hoja WS conserva su ubicación actual; W9 no mueve ni crea otra hoja para ella.
- El cruce de históricos de precio ahora descarta registros con estatus inactivo/vencido/cancelado y fechas fuera de vigencia.
- Se mantienen únicamente promociones activas al día de ejecución; las fuentes sin columnas de estatus/vigencia conservan su snapshot de precio para no perder históricos válidos.
- Los campos `Historico_*` que W9 escribe en `Inventario Plano` se actualizan desde el último archivo disponible por carpeta, ya filtrado a promociones vigentes.

## 2026-11-12

- Agregado cruce local de `Catálogos BQ` para completar únicamente campos descriptivos faltantes (`Cat_Desc`, subcategoría, `CATID`, dirección, departamento, división y comprador), sin sobrescribir datos válidos de BigQuery.
- La rutina genera `Inventarios/auditoria_catalogo_w9.csv` con faltantes antes/después, campos completados, fuentes de cruce y estatus por ítem.
- Se publican en `Metadatos` y en el log los ítems que siguen pendientes y el número de campos completados.

## 2026-11-12

- El query de inventarios conserva los registros cuyo club no tiene coincidencia en `Catalogo_Clubes`; el filtro de tipo de tienda ya no convierte implícitamente el `LEFT JOIN` en `INNER JOIN`.
- Se eliminó el `LIMIT 1000` para que la salida incluya el 100% de los ítems resultantes.
- La salida usa `FULL OUTER JOIN` entre inventario y ventas para incluir también ítems con venta pero sin inventario; el `Item_Nbr` se conserva desde cualquiera de las dos fuentes.

## 2026-11-10

- W9 deja de copiar la salida hacia `Inventarios x Item dinamico.xlsx`; las siguientes corridas publicarán únicamente `Inventarios x Item.xlsx`.
- En `query_inventario_plano_muestra.sql`, el bloque de valuación dejó de exponer `OH_Costo_MXN` y sus desgloses; ahora usa valor comercial (`OH_Retail_MXN`) total, Club, FC MX y FC MTY.
- Agregado el bloque Center Points desde `Catálogos BQ/Center Points.xlsx`, con piezas, valor retail y OOS para CP total, CP_JDM y CP_SF.
- CP total incluye las clasificaciones `CP`, `CP_JDM` y `CP_SF`; se agregaron también las tasas OOS de cada nivel.

## 2026-11-09

- La reconstrucción diaria ahora parte de `Inventarios x Item.xlsx` como
  plantilla editable del usuario y actualiza únicamente valores de campos.
- Se conservan estilos y formatos por celda, colores de encabezados, merges,
  anchos, filtros y demás estructura del libro; ya no se genera un workbook
  nuevo con `WriteOnlyWorkbook` para producción.
- La salida se construye en temporal y se publica por reemplazo atómico, por
  lo que un fallo conserva el último archivo válido.

## 2026-11-06

- Corregido `Inventario Total` para que siempre se recalcule, sin tomar valores heredados de históricos o del formato. Para subcategorías 91 y 97 usa `Inventario_DSV + OH_FC_MX + OH_FC_MTY`; para el resto usa `OH_Club + Inventario_DSV + OH_FC_MX + OH_FC_MTY`.
- Agregada auditoría de discrepancias corregidas en `Metadatos` y en el log de W9.
- La corrección se ejecuta antes de escribir cada fila y evita arrastrar el valor del día anterior.

## 2026-10-31

- **Carga DSV optimizada:** el snapshot completo ahora se escribe en la hoja `DSV` mediante una sola asignación matricial de Excel COM, en lugar de una llamada por celda.
- **Alcance reducido para estabilidad:** W9 ahora actualiza únicamente `Inventarios x Item.xlsx` e `Inventarios x Item dinamico.xlsx`.
- Se excluyó `Detalle Inventarios.xlsx`, cuyas conexiones SharePoint antiguas provocaban bloqueos largos en Excel COM.
- Los backups y validaciones también se limitan a los dos libros operativos.
- Si el libro dinámico reporta únicamente fallos de Power Query/OLE heredados,
  W9 conserva los datos integrados y devuelve OK con advertencias; W10
  reconstruye la salida EFI mediante el query operativo y no depende de esas
  conexiones locales.

## 2026-10-28

- Se integró el CSV DSV más reciente disponible (`Catalogo_08-10-2026_tJ1MP.csv`) en la pestaña `DSV` de `Inventarios x Item.xlsx`.
- Se actualizaron los datos de la pestaña `Inventario Plano` mediante la llave `Item_Nbr` ↔ `UPC`: 3,167 filas DSV y 3,139 coincidencias con inventario.
- El libro fuente quedó guardado y respaldado con sello `20261028_082714`.
- Las fuentes externas de SharePoint/OneDrive de los otros libros siguen generando 5 advertencias de refresco en Excel COM; no se reporta falso éxito.

## 2026-09-30

- Rutina inicial para actualizar en segundo plano los tres reportes de
  inventarios de E-Catman.
- Usa Excel COM invisible, refresca `RefreshAll`, PivotCaches y tablas
  dinámicas, calcula y guarda cada libro.
- Crea backup fechado antes de cada actualización.
- Se identificaron las causas de los refrescos fallidos: el libro dinámico
  requiere el proveedor local `Microsoft.Mashup.OleDb.1` (Power Query), y
  `Detalle Inventarios.xlsx` conserva rutas SharePoint antiguas/mal formadas.
- La rutina ahora intenta reparar enlaces conocidos a las copias locales de
  `Directorio Sams 181225.xlsx` y `catalogos Sams.xlsx`, y devuelve código de
  error si queda algún PivotCache o tabla dinámica sin refrescar.
