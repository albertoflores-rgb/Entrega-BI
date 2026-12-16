-- ============================================================
-- query_diario_raw_template.sql
-- Variante DIARIA (07-sep-2026, reemplaza query_mensual_raw_template.sql)
-- del historico_app del NEGOCIO COMPLETO: los 6 equipos de E-Catman +
-- Abarrotes + las 5 categorias "huerfanas" (mismo universo de 76
-- categorias que el tablero "Total Departamentos" -- ver
-- teams_config.all_cat_nbrs_universe()).
--
-- Por que se migro de Mes a Dia (pedido explicito de Alberto
-- 07-sep-2026): la version mensual colapsaba a Anio x Mes DENTRO del
-- query (cte_ventas_mensual), perdiendo la fecha exacta. La UNICA
-- diferencia real contra la version mensual es que este query se
-- detiene un paso antes -- ya no colapsa cte_ventas_diaria a mes, la
-- deja tal cual (Fecha x Item) y le pega Anio/Mes/Dia como columnas
-- normales antes de unir con dimensiones. db.py sigue agregando a
-- Anio/Mes en DuckDB (mismo SQL de siempre, sin cambios) -- la
-- diferencia es que ahora agrega LOCAL sobre datos diarios completos
-- en vez de que BigQuery ya le entregue el mes pre-sumado. Esto deja
-- la puerta abierta a futuras vistas por dia sin tener que volver a
-- pagar un query a BigQuery.
--
-- COSTO/PRECIO REAL POR SEMANA (agregado 07-sep-2026, pedido explicito
-- de Alberto): `wmt-edw-prod.MX_WC_VM.SKU_DLY_POS` (la MISMA tabla que
-- ya usamos para piezas/pesos) trae las columnas COST y SELL_PRICE --
-- un valor unico por STORE_NBR x ITEM_NBR x WM_YR_WK (constante toda
-- la semana comercial, NO desglosado por dia como QTY/SALES_AMT,
-- confirmado con INFORMATION_SCHEMA antes de usarlo). Esto reemplaza
-- el snapshot de HOY de MDSE_INVENTORY (cte_costo_item) como fuente
-- PRIMARIA de costo -- ahora el margen LY 2025 usa el costo REAL que
-- tenia el item en 2025, no el costo de HOY aplicado retroactivamente.
-- MDSE_INVENTORY se queda como FALLBACK (Costo_Unit_Snapshot) para
-- periodos/items sin venta fisica (ej. item que solo vendio en .com
-- ese mes, donde SKU_DLY_POS no tiene fila) -- ver db.py para el
-- fallback en Python.
--
-- Costo de BQ: validado con dry-run comparativo 07-sep-2026 -- agregar
-- COST/SELL_PRICE sube el escaneo de SKU_DLY_POS ~14%, que sobre el
-- rango completo (2025-01-01 -> hoy, ~15-16 GB sin estas columnas) se
-- traduce en ~2-2.3 GB adicionales (~17-18 GB total). El resto del
-- costo (Sams_Ventas, ITEM_DESC, etc.) no cambia -- domina el rango de
-- fechas escaneado, no el grano de salida ni las columnas extra de
-- SKU_DLY_POS.
-- ============================================================

DECLARE date_ini DATE DEFAULT DATE '{DATE_INI}';
DECLARE date_fin DATE DEFAULT DATE '{DATE_FIN}';

WITH

cte_pos_diario AS (
  SELECT
    a.STORE_NBR,
    a.ITEM_NBR,
    d.gregorian_date,
    a.COST,
    a.SELL_PRICE,
    ( a.SAT_QTY * d.sat_mult + a.SUN_QTY * d.sun_mult
    + a.MON_QTY * d.mon_mult + a.TUE_QTY * d.tue_mult
    + a.WED_QTY * d.wed_mult + a.THU_QTY * d.thu_mult
    + a.FRI_QTY * d.fri_mult )                       AS piezas_dia,
    ( a.SAT_SALES_AMT * d.sat_mult + a.SUN_SALES_AMT * d.sun_mult
    + a.MON_SALES_AMT * d.mon_mult + a.TUE_SALES_AMT * d.tue_mult
    + a.WED_SALES_AMT * d.wed_mult + a.THU_SALES_AMT * d.thu_mult
    + a.FRI_SALES_AMT * d.fri_mult )                 AS pesos_dia
  FROM `wmt-edw-prod.MX_WC_VM.SKU_DLY_POS`        AS a
  INNER JOIN `wmt-edw-prod.MX_WM_VM.CALENDAR_DAY`  AS d ON a.WM_YR_WK = d.wm_yr_wk
  WHERE d.gregorian_date BETWEEN date_ini AND date_fin
),

-- Costo/Precio REAL ponderado por volumen de piezas del dia (mismo
-- patron de ponderacion que ya usa el resto de la app, ej.
-- cte_costo_item / cost_sql en db.py) -- se cargan los NUMERADORES
-- (Costo_x_Pzas_Fisico, PrecioLista_x_Pzas_Fisico) en vez del
-- promedio ya dividido, para que cualquier reagregacion posterior
-- (mes, YTD, LY total) en DuckDB siga ponderando correcto sin
-- "promediar promedios".
cte_ventas_fisico_diario AS (
  SELECT
    v.gregorian_date  AS Fecha,
    b.Old_NBR         AS ITEM_NBR,
    SUM(v.piezas_dia) AS Venta_Pzas_Fisico,
    SUM(v.pesos_dia)  AS Venta_Pesos_Fisico,
    SUM(v.piezas_dia * v.COST)       AS Costo_x_Pzas_Fisico,
    SUM(v.piezas_dia * v.SELL_PRICE) AS PrecioLista_x_Pzas_Fisico
  FROM cte_pos_diario v
  INNER JOIN `wmt-edw-prod.MX_WC_VM.ITEM_DESC` b ON v.ITEM_NBR = b.ITEM_NBR
  GROUP BY v.gregorian_date, b.Old_NBR
  HAVING SUM(v.piezas_dia) <> 0 OR SUM(v.pesos_dia) <> 0
),

cte_ventas_com_diario AS (
  SELECT
    DATE(s.sales_order_detail_order_created_date)                  AS Fecha,
    SAFE_CAST(s.sales_order_detail_item_id_short AS INT64)          AS ITEM_NBR,
    SUM(s.sales_order_detail_commercial_sale_qty_base)                 AS Venta_Pzas_Com,
    SUM(s.sales_order_detail_net_paid_orders_wo_shipping_amount_1)     AS Venta_Pesos_Com
  FROM `wmt-mx-dl-controlledmgzn-prod.ecom.Sams_Ventas` AS s
  WHERE
    DATE(s.sales_order_detail_order_created_date) BETWEEN date_ini AND date_fin
    AND s.sales_order_detail_commercial_sale_qty_base > 0
    AND s.sales_order_detail_item_id_short IS NOT NULL
  GROUP BY
    DATE(s.sales_order_detail_order_created_date),
    SAFE_CAST(s.sales_order_detail_item_id_short AS INT64)
),

-- A diferencia de la version mensual, AQUI YA NO SE COLAPSA a mes --
-- se queda a grano Fecha x Item, con Anio/Mes/Dia como columnas
-- normales (extraidas una sola vez) para que db.py pueda seguir
-- agregando por Anio/Mes exactamente igual que antes.
cte_ventas_diaria AS (
  SELECT
    COALESCE(f.Fecha, c.Fecha)         AS Fecha,
    COALESCE(f.ITEM_NBR, c.ITEM_NBR)   AS ITEM_NBR,
    COALESCE(f.Venta_Pzas_Fisico, 0)   AS Venta_Pzas_Fisico,
    COALESCE(f.Venta_Pesos_Fisico, 0)  AS Venta_Pesos_Fisico,
    COALESCE(c.Venta_Pzas_Com, 0)      AS Venta_Pzas_Com,
    COALESCE(c.Venta_Pesos_Com, 0)     AS Venta_Pesos_Com,
    COALESCE(f.Costo_x_Pzas_Fisico, 0)       AS Costo_x_Pzas_Fisico,
    COALESCE(f.PrecioLista_x_Pzas_Fisico, 0) AS PrecioLista_x_Pzas_Fisico
  FROM cte_ventas_fisico_diario f
  FULL OUTER JOIN cte_ventas_com_diario c
    ON  f.Fecha    = c.Fecha
    AND f.ITEM_NBR = c.ITEM_NBR
),

cte_dim_item AS (
  SELECT DISTINCT
    b.Old_NBR                AS ITEM_NBR,
    b.PRIMARY_DESC            AS ITEM_DESC_1,
    b.CATEGORY_NBR            AS CAT_NBR,
    cat.Categoria             AS CAT_NOMBRE,
    b.SUB_CATEGORY_NBR        AS SUBCAT_NBR,
    cat.Sub_Categoria         AS SUBCAT_NOMBRE
  FROM `wmt-edw-prod.MX_WC_VM.ITEM_DESC` b
  LEFT JOIN `wmt-mx-dl-controlledmgzn-prod.Black_Bird.Catalogo_Cat_Subcat` AS cat
    ON  SAFE_CAST(cat.Categoria_NBR AS INT64) = b.CATEGORY_NBR
    AND SAFE_CAST(cat.Sub_Categoria_Code AS INT64) = b.SUB_CATEGORY_NBR
  WHERE b.TYPE_CODE IN ('22', '20')
),

-- Costo/Precio de referencia -- snapshot ACTUAL de MDSE_INVENTORY, se
-- queda SOLO como FALLBACK (ver db.py) para periodos/items sin venta
-- fisica en SKU_DLY_POS (ej. item que solo vendio en .com ese mes).
cte_costo_item AS (
  SELECT
    b.Old_NBR           AS ITEM_NBR,
    AVG(a.UNIT_COST)    AS Costo_Unit_Snapshot,
    AVG(a.UNIT_SELL)    AS Precio_Venta_Snapshot
  FROM `wmt-edw-prod.MX_WC_VM.MDSE_INVENTORY` a
  JOIN `wmt-edw-prod.MX_WC_VM.ITEM_DESC` b ON a.ITEM_NBR = b.ITEM_NBR
  WHERE b.CATEGORY_NBR IN UNNEST(@cat_filter)
  GROUP BY b.Old_NBR
)

-- ============================================================
-- Consulta final: grano Fecha x Item (SIN Club) + Anio/Mes/Dia + dims
-- + costo/precio real (SKU_DLY_POS) + snapshot de respaldo (MDSE_INVENTORY).
-- ============================================================
SELECT
  T1.Fecha,
  EXTRACT(YEAR FROM T1.Fecha)  AS Anio,
  EXTRACT(MONTH FROM T1.Fecha) AS Mes,
  EXTRACT(DAY FROM T1.Fecha)   AS Dia,
  T2.CAT_NBR, T2.CAT_NOMBRE, T2.SUBCAT_NBR, T2.SUBCAT_NOMBRE,
  T1.ITEM_NBR, T2.ITEM_DESC_1,
  T1.Venta_Pzas_Fisico, T1.Venta_Pesos_Fisico,
  T1.Venta_Pzas_Com, T1.Venta_Pesos_Com,
  T1.Costo_x_Pzas_Fisico, T1.PrecioLista_x_Pzas_Fisico,
  T4.Costo_Unit_Snapshot, T4.Precio_Venta_Snapshot
FROM cte_ventas_diaria AS T1
JOIN cte_dim_item AS T2
  ON T1.ITEM_NBR = T2.ITEM_NBR
LEFT JOIN cte_costo_item AS T4
  ON T1.ITEM_NBR = T4.ITEM_NBR
WHERE T2.CAT_NBR IN UNNEST(@cat_filter)
