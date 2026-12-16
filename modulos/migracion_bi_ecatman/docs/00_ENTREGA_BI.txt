# Paquete de sesión — Migración de rutinas BI

**Proyecto:** actualización de inventarios, construcción de tableros Insights y mini-app Histórico V2
**Audiencia:** equipo de BI
**Repositorio origen:** `C:\Users\a0f07dn\Documents\puppy_workspace`
**Fecha de entrega:** 2026-12-16

## Objetivo

Transferir a BI el contexto operativo y técnico de tres rutinas productivas,
para que el equipo pueda mantenerlas, diagnosticar fallos y modificar consultas
sin depender del autor original.

## Documentos entregados

1. **`01_SESION_W9_Inventarios.md`** — actualización diaria de `Inventarios x Item.xlsx`.
2. **`02_SESION_W6_Tableros.md`** — orquestación y construcción de tableros Insights E-Catman.
3. **`03_SESION_Historico_App_V2.md`** — mini-app diaria, histórico y simuladores.
4. **Este índice (`00_ENTREGA_BI.md`)** — alcance, artefactos y orden recomendado de lectura.

Los documentos apuntan a código y SQL versionados. No se incluyen credenciales,
perfiles de navegador, archivos de OneDrive ni snapshots productivos pesados.

## Mapa de rutinas

| Rutina | Frecuencia | Entrada principal | Salida principal | Scheduler |
|---|---:|---|---|---|
| W9 Inventarios | diaria, 06:00 | Excel operativo + snapshot DSV | `Inventarios x Item.xlsx` | `InventariosEcatman600AM` / `InventarioPlanoInsights0600AM` según flujo activo |
| W6 Tableros | diaria, 07:00 | Query BQ combinado + fuentes locales | HTML/JSON de Abarrotes y 6 equipos | `TablerosEcatmanConsolidado700AM` |
| Histórico V2 | semanal, viernes 10:00 | BQ diario + BQ margen | Parquet + ZIP de distribución | `MiniAppV2RefreshViernes10AM` |

## Dependencias y accesos

- VPN Walmart o Eagle WiFi, sesión Windows iniciada y OneDrive disponible.
- BigQuery en proyecto de facturación `wmt-intl-cons-mx-users` cuando el script
  lo indique explícitamente.
- AD group habitual para ventas/inventarios: `gcp-prod-mx-fin-sales-dl-rpt-reader`.
- DSV requiere sesión persistente local iniciada en el portal; la rutina no
  almacena credenciales en código.
- Cada rutina debe usar su propio `.venv`; no sustituirlo por Python del sistema.

## Racional transversal

- **Una sola fuente de verdad por etapa:** W9 conserva la plantilla editable;
  W6 usa queries parametrizados y plantillas compartidas; Histórico V2 mantiene
  un snapshot columnar local para consultas rápidas.
- **Grano base correcto:** inventario por ítem; tableros por ítem/categoría;
  Histórico V2 por fecha × ítem. Los roll-ups se hacen después, no se mezclan
  agregaciones incompatibles.
- **Guardrails antes de publicar:** backups, validación de filas/categorías,
  reemplazo atómico y logs. Si una validación falla, se conserva la última salida.
- **Costo explícito:** las consultas históricas recorren tablas grandes; el
  calendario de ejecución evita repetir consultas caras sin necesidad.

## Orden recomendado para la sesión

1. Leer este índice.
2. Revisar `01_SESION_W9_Inventarios.md` para entender el contrato de datos.
3. Revisar `02_SESION_W6_Tableros.md` para entender la dependencia W9 → W6.
4. Revisar `03_SESION_Historico_App_V2.md` para el refresh semanal y el costo BQ.
5. Ejecutar primero los comandos de validación en modo controlado; no cambiar
   el scheduler productivo durante la primera sesión.
