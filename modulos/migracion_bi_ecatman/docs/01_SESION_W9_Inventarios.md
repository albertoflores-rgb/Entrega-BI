# Sesión BI 01 — W9 Actualización de inventarios

## 1. Propósito

Actualizar de forma segura el libro operativo `Inventarios x Item.xlsx`,
conservando su diseño, hojas, formatos y campos editados por el usuario.
La rutina agrega el snapshot DSV y deja el inventario listo para consumo de
las rutinas posteriores.

**Código:** `rutinas/W9_Actualizar_Inventarios/`
**Log:** `rutinas/W9_Actualizar_Inventarios/run.log`
**Backup:** `rutinas/W9_Actualizar_Inventarios/backups/`

## 2. Flujo operativo

1. Carga configuración de rutas locales.
2. Verifica que exista el libro productivo.
3. Descarga inventario DSV con Edge/Playwright y sesión persistente.
4. Genera backup fechado antes de modificar el libro.
5. Integra DSV por `Item_Nbr` del inventario contra `UPC` del export DSV.
6. Abre Excel COM invisible y actualiza PivotCaches y tablas dinámicas.
7. Calcula y guarda; los enlaces externos conocidos se reparan a copias locales.
8. La reconstrucción plana/EFI puede alimentar W10/W6; W9 no publica un libro
   dinámico alterno ni `Detalle Inventarios.xlsx`.

El código evita `RefreshAll` porque algunas conexiones SharePoint antiguas pueden
quedarse esperando indefinidamente. Los fallos quedan como advertencias cuando
son conexiones heredadas y no invalidan los datos integrados.

## 3. Contrato de datos

- **Llave primaria operativa:** `Item_Nbr`.
- **DSV:** `Item_Nbr` ↔ `UPC`; no usar `Item_Nbr_Raw` como llave.
- **Inventario:** se calcula con OH disponible y conserva la estructura de la
  plantilla existente.
- **Históricos/promociones:** solo vigentes al día de corrida; se descartan
  registros inactivos, vencidos o cancelados cuando la fuente permite clasificarlos.
- **Delivery Types:** cruce por `Item_Nbr` en los encabezados existentes:
  `Tipos de Entrega`, `Principal taxonomy`, `Estatus eCommerce` y
  `Revisión reglas delivery`.
- **Catálogo:** completa únicamente campos descriptivos faltantes; no sobrescribe
  datos válidos de BigQuery. La auditoría queda en `Inventarios/auditoria_catalogo_w9.csv`.
- **Validación de sitio:** se preserva por `Item_Nbr` aun si cambia el orden de filas.

## 4. Queries y scripts entregados

| Artefacto | Uso | Racional |
|---|---|---|
| `ims_inventario_por_item.sql` | Inventario IMS consolidado por artículo | Calcula `ON_HAND_QTY = STOCK - RESERVE` por shipnode y después consolida por ítem. |
| `query_inventario_plano_muestra.sql` | Query EFI para reconstrucción plana y validación | Une inventario/ventas, conserva ítems con venta sin inventario mediante `FULL OUTER JOIN`, y agrega venta digital, OH, Center Points y semáforo. |
| `main.py` | Refresh COM productivo | Modifica la plantilla existente, crea backup y guarda con control de errores. |
| `download_dsv.py` + `merge_dsv_inventory.py` | Captura y cruce DSV | DSV se integra localmente; evita volver a consultar BigQuery para esa fuente. |
| `delivery_types.py` / `fix_delivery_types_today.py` | Cruce/corrección Delivery Types | Mantiene el archivo fuente separado y deja trazabilidad de coincidencias. |
| `catalog_enrichment.py` | Enriquecimiento de catálogo | Completa solo vacíos y genera auditoría. |

**Nota:** `main.py` de W9 actualiza el libro con Excel COM. El query EFI es el
respaldo de la reconstrucción plana usada por el flujo de disponibilidad/EFI;
no confundir ambos caminos ni agregar una segunda publicación sin validación.

## 5. Racional de construcción

- **Plantilla, no reconstrucción total:** preserva formato, filtros, anchos,
  merges y personalizaciones; evita romper el contrato visual de BI.
- **Backups antes de escribir:** permite rollback por fecha.
- **Reemplazo atómico en reconstrucciones:** un error no deja un archivo parcial.
- **Separación de fuentes:** DSV, catálogo, delivery y promociones se pueden
  diagnosticar independientemente.
- **`FULL OUTER JOIN` en ventas/inventario:** evita perder ítems que venden en
  `.com` pero todavía no tienen fila de inventario.

## 6. Instalación y operación

```cmd
cd rutinas\W9_Actualizar_Inventarios
uv venv
uv pip install -r requirements.txt --index-url https://pypi.ci.artifacts.walmart.com/artifactory/api/pypi/external-pypi/simple --allow-insecure-host pypi.ci.artifacts.walmart.com
.venv\Scripts\python.exe setup_scheduler.py install
```

Para una corrida controlada, ejecutar el launcher definido por la rutina y
revisar `run.log` y el backup generado antes de entregar el archivo.

## 7. Checklist de aceptación BI

- [ ] El libro fuente existe y se creó backup fechado.
- [ ] DSV descargado, número de filas y coincidencias registrados.
- [ ] `Inventario Plano` conserva encabezados y validaciones de sitio.
- [ ] No se perdió ninguna hoja, formato ni columna administrada por usuario.
- [ ] `auditoria_catalogo_w9.csv` revisada: faltantes clasificados como `PENDIENTE`.
- [ ] Excel cerró correctamente y el archivo abre sin reparación.
- [ ] W6 solo se dispara después de que el inventario quedó guardado.
- [ ] Cualquier warning de SharePoint/Power Query está documentado; no marcarlo
  como éxito silencioso.
