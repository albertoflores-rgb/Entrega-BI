-- E-Catman: Inventario Item Total + Venta Click FY2025/FY2026 + diario Nov-2026
-- No incluye venta física ni Adobe.
DECLARE fecha_corte DATE DEFAULT CURRENT_DATE('America/Mexico_City');
DECLARE fy25_ini DATE DEFAULT DATE '2025-01-01';
DECLARE fy25_fin DATE DEFAULT DATE '2025-12-31';
DECLARE fy26_ini DATE DEFAULT DATE '2026-01-01';
DECLARE fecha_diaria_fin DATE DEFAULT LEAST(fecha_corte, DATE '2026-11-30');

WITH center_points AS (
  -- Catálogo local: Center Points.xlsx
  -- CP es solo el bloque CP; CP_JDM y CP_SF son bloques aditivos separados.
  SELECT * FROM UNNEST([
    STRUCT(4790 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(4911 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(4913 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(4973 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6227 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6233 AS Club_Nbr, 'CP_JDM' AS Tipo_CP),
    STRUCT(6236 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6240 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6241 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6258 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6286 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6297 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6312 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6322 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6392 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6469 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6470 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6513 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6563 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6578 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6583 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(6586 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(8122 AS Club_Nbr, 'CP' AS Tipo_CP),
    STRUCT(8124 AS Club_Nbr, 'CP_SF' AS Tipo_CP),
    STRUCT(8240 AS Club_Nbr, 'CP' AS Tipo_CP)
  ])
),
inventario_club AS (
SELECT

  -- ── Ítem ────────────────────────────────────────────────
  b.Old_NBR                                               AS Item_Nbr,
  b.PRIMARY_DESC                                          AS Item_Desc_1,
  b.SECONDARY_DESC                                        AS Item_Desc_2,
  e.DIRECCION                                             AS Direccion,
  e.DIVISION                                              AS Departamento,
  b.CATEGORY_NBR                                          AS Cat_Nbr,
  e.CATDESC                                               AS Cat_Desc,
  b.SUB_CATEGORY_NBR                                      AS Sub_Cat_Nbr,
  f.Sub_Categoria                                         AS Sub_Cat_Desc,
  f.Cat_SubCat                                            AS Cat_Sub_Cat,
  b.TYPE_CODE                                             AS Tipo,
  b.Status_Code											  AS Status,
  b.VENDOR_NAME                                           AS Proveedor,
  CAST(b.VENDOR_NBR AS NUMERIC) * 1000
    + CAST(b.VENDOR_NBR_DEPT AS NUMERIC) * 10
    + CAST(b.VENDOR_NBR_SEQ  AS NUMERIC)                 AS Vendor_Nbr,

  -- ── Resurtido ────────────────────────────────────────────────
  e.COMPRADOR                                             AS Comprador,
  e.GERENTE                                               AS Gerente_Resurtido,
  e.RESURTIDOR                                            AS Resurtidor,
  b.EFFECTIVE_DATE                                        AS IED,
  b.OBSOLETE_DATE                                         AS ICD,

  -- ── Club ────────────────────────────────────────────────

  a.CLUB_NBR                                              AS Club_Nbr,
  d.store_NAME                                             AS Club_Name,
  g.Tipo_Tienda                                           AS Tipo_Det,
  cp.Tipo_CP                                             AS Tipo_CP,
  -- ── Inventario ──────────────────────────────────────────
  a.ONSITE_ONHAND_QTY                                     AS OH_Piso,
  a.OFFSITE_ONHAND_QTY                                    AS OH_Trastienda,
  (a.ONSITE_ONHAND_QTY + a.OFFSITE_ONHAND_QTY)           AS OH_Total,
  a.ON_ORDER_QTY                                          AS OO_En_Orden,


  -- ── Valuación ───────────────────────────────────────────
  a.UNIT_COST                                             AS Costo_Unit,
  a.UNIT_SELL                                             AS Precio_Venta,
  ROUND((a.ONSITE_ONHAND_QTY + a.OFFSITE_ONHAND_QTY)
        * a.UNIT_SELL, 2)                                 AS OH_Retail_MXN,
  ROUND(a.ON_ORDER_QTY * a.UNIT_SELL, 2)                 AS OO_Retail_MXN,

  -- ── Fechas de vigencia ──────────────────────────────────
  a.ITEM_ON_SHELF_DATE                                    AS Fecha_Inicio,
  a.ITEM_OFF_SHELF_DT                                     AS Fecha_Fin,
  CURRENT_DATE('America/Mexico_City')                     AS Fecha_Corte,

  -- ── Semáforo OH ─────────────────────────────────────────
  CASE
    WHEN (a.ONSITE_ONHAND_QTY + a.OFFSITE_ONHAND_QTY) = 0
                                                THEN '🔴 OOS'
    WHEN (a.ONSITE_ONHAND_QTY + a.OFFSITE_ONHAND_QTY) BETWEEN 1  AND 5
                                                THEN '🟡 Crítico  (<6)'
    WHEN (a.ONSITE_ONHAND_QTY + a.OFFSITE_ONHAND_QTY) BETWEEN 6  AND 20
                                                THEN '🟠 Bajo    (6-20)'
    ELSE                                             '🟢 OK'
  END                                                     AS Semaforo_OH,

  -- ── Flag OOS activo (ítem activo pero sin stock ni orden) ──
  CASE
    WHEN b.TYPE_CODE = 'A'
     AND (a.ONSITE_ONHAND_QTY + a.OFFSITE_ONHAND_QTY) = 0
     AND a.ON_ORDER_QTY = 0                     THEN 'OOS_ACTIVO'
    ELSE NULL
  END                                                     AS Flag_OOS_Activo,

   if((g.tipo_tienda = "Club" and a.ONSITE_ONHAND_QTY > 0) ,a.club_nbr , 0) AS Club_con_Inventario

  -- Informacion Compras y Resurtido


FROM `wmt-edw-prod.MX_WC_VM.MDSE_INVENTORY`  AS a
LEFT JOIN `wmt-edw-prod.MX_WC_VM.ITEM_DESC`       AS b ON  (a.ITEM_NBR = b.ITEM_NBR)
LEFT JOIN `wmt-edw-sandbox.Black_Bird.Catalogo_CatID` AS c ON (b.CATEGORY_NBR = c.cat_id)
LEFT JOIN wmt-edw-prod.MX_WC_VM.STORE_INFO AS d ON (a.CLUB_NBR = d.store_NBR)
LEFT JOIN `wmt-edw-sandbox.Black_Bird.Catalogo_Cat_Compradores` AS e ON (b.CATEGORY_NBR = e.DEPT_NBR)
LEFT JOIN `wmt-edw-sandbox.Black_Bird.Catalogo_Cat_Subcat` AS f ON (CONCAT (CAST(b.CATEGORY_NBR AS STRING),"-",CAST(b.Sub_CATEGORY_NBR AS STRING)) = f.Cat_SubCat)
LEFT JOIN `wmt-edw-sandbox.Black_Bird.Catalogo_Clubes` AS g on (a.club_nbr = g.club_nbr)
LEFT JOIN center_points AS cp ON (a.CLUB_NBR = cp.Club_Nbr)

WHERE (a.club_nbr IS NULL OR a.club_nbr NOT IN (
  5808, 6269, 6389, 7101, 7573, 7475, 8103, 8691
))
  -- Conserva inventario aun cuando el club no tenga match en el catálogo.
  -- Un filtro directo sobre g convertiría este LEFT JOIN en un INNER JOIN
  -- implícito y descartaría esos registros.
  AND (g.tipo_tienda IS NULL OR g.tipo_tienda NOT IN (
    "Staff", "Ex CA", "Cedis Devoluciones", "Transpo", "WMG",
    "Medimart", "Import", "Prueba"
  ))
  -- Categorías Abarrotes e Impulso (comentar línea para ver todo)
  --b.CATEGORY_NBR IN UNNEST(_CATS)

  -- Status ítem
  --AND b.TYPE_CODE IN UNNEST(_STATUS)

  -- Filtros opcionales (descomentar según necesidad)

  -- AND a.CLUB_NBR IN UNNEST(_CLUBS)
  -- AND b.Old_NBR  IN UNNEST(_ITEMS)
),
inventario_item AS (
  SELECT
    Item_Nbr,
    ANY_VALUE(Item_Desc_1) AS Item_Desc_1,
    ANY_VALUE(Item_Desc_2) AS Item_Desc_2,
    ANY_VALUE(Direccion) AS Direccion,
    ANY_VALUE(Departamento) AS Departamento,
    ANY_VALUE(Cat_Nbr) AS Cat_Nbr,
    ANY_VALUE(Cat_Desc) AS Cat_Desc,
    ANY_VALUE(Sub_Cat_Nbr) AS Sub_Cat_Nbr,
    ANY_VALUE(Sub_Cat_Desc) AS Sub_Cat_Desc,
    ANY_VALUE(Tipo) AS Tipo,
    ANY_VALUE(Status) AS Status,
    ANY_VALUE(Proveedor) AS Proveedor,
    SUM(COALESCE(OH_Total, 0)) AS OH_Total,
    SUM(IF(Tipo_Det = 'Club' AND Tipo_CP IS NULL, COALESCE(OH_Total, 0), 0)) AS OH_Club,
    SUM(IF(Tipo_Det = 'FC MX', COALESCE(OH_Total, 0), 0)) AS OH_FC_MX,
    SUM(IF(Tipo_Det = 'FC MTY', COALESCE(OH_Total, 0), 0)) AS OH_FC_MTY,
    SUM(IF(Tipo_CP = 'CP', COALESCE(OH_Total, 0), 0)) AS OH_CP_Total,
    SUM(IF(Tipo_CP = 'CP_JDM', COALESCE(OH_Total, 0), 0)) AS OH_CP_JDM_Total,
 	SUM(IF(Tipo_CP = 'CP_SF', COALESCE(OH_Total, 0), 0)) AS OH_CP_SF_Total,
    SUM(COALESCE(OO_En_Orden, 0)) AS OO_En_Orden,
    SUM(COALESCE(OH_Retail_MXN, 0)) AS OH_Retail_MXN,
    SUM(IF(Tipo_Det = 'Club' AND Tipo_CP IS NULL, COALESCE(OH_Retail_MXN, 0), 0)) AS OH_Retail_Club_MXN,
    SUM(IF(Tipo_Det = 'FC MX', COALESCE(OH_Retail_MXN, 0), 0)) AS OH_Retail_FC_MX_MXN,
    SUM(IF(Tipo_Det = 'FC MTY', COALESCE(OH_Retail_MXN, 0), 0)) AS OH_Retail_FC_MTY_MXN,
    SUM(IF(Tipo_CP = 'CP', COALESCE(OH_Retail_MXN, 0), 0)) AS OH_CP_Retail_MXN,
    SUM(IF(Tipo_CP = 'CP_JDM', COALESCE(OH_Retail_MXN, 0), 0)) AS OH_CP_JDM_Retail_MXN,
    SUM(IF(Tipo_CP = 'CP_SF', COALESCE(OH_Retail_MXN, 0), 0)) AS OH_CP_SF_Retail_MXN,
    SUM(COALESCE(OO_Retail_MXN, 0)) AS OO_Retail_MXN,
    COUNT(DISTINCT IF(Tipo_Det = 'Club' AND Tipo_CP IS NULL, Club_Nbr, NULL)) AS Tiendas_Club_Alineadas,
    COUNT(DISTINCT IF(Tipo_Det = 'FC MX', Club_Nbr, NULL)) AS Tiendas_FC_MX,
    COUNT(DISTINCT IF(Tipo_Det = 'FC MTY', Club_Nbr, NULL)) AS Tiendas_FC_MTY,
    COUNT(DISTINCT Club_Nbr) AS Tiendas_Alineadas,
    COUNT(DISTINCT IF(Tipo_Det = 'Club' AND Tipo_CP IS NULL AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)) AS OOS_Item_Club_Count,
    COUNT(DISTINCT IF(Tipo_Det = 'FC MX' AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)) AS OOS_FC_MX_Count,
    COUNT(DISTINCT IF(Tipo_Det = 'FC MTY' AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)) AS OOS_FC_MTY_Count,
    COUNT(DISTINCT IF(Tipo_CP = 'CP' AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)) AS OOS_CP_Count,
    COUNT(DISTINCT IF(Tipo_CP = 'CP_JDM' AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)) AS OOS_CP_JDM_Count,
    COUNT(DISTINCT IF(Tipo_CP = 'CP_SF' AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)) AS OOS_CP_SF_Count,
    COUNT(DISTINCT IF(COALESCE(OH_Total, 0) > 0, Club_Nbr, NULL)) AS Tiendas_Con_OH,
    SAFE_DIVIDE(
      COUNT(DISTINCT IF(Tipo_Det = 'Club' AND Tipo_CP IS NULL AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)),
      COUNT(DISTINCT IF(Tipo_Det = 'Club' AND Tipo_CP IS NULL, Club_Nbr, NULL))
    ) AS OOS_Item_Club_Rate,
    SAFE_DIVIDE(
      COUNT(DISTINCT IF(Tipo_CP = 'CP' AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)),
      COUNT(DISTINCT IF(Tipo_CP = 'CP', Club_Nbr, NULL))
    ) AS OOS_CP_Rate,
     SAFE_DIVIDE(
      COUNT(DISTINCT IF(Tipo_CP = 'CP_JDM' AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)),
      COUNT(DISTINCT IF(Tipo_CP = 'CP_JDM', Club_Nbr, NULL))
    ) AS OOS_CP_JDM_Rate,
    SAFE_DIVIDE(
      COUNT(DISTINCT IF(Tipo_CP = 'CP_SF' AND COALESCE(OH_Total, 0) <= 0, Club_Nbr, NULL)),
      COUNT(DISTINCT IF(Tipo_CP = 'CP_SF', Club_Nbr, NULL))
    ) AS OOS_CP_SF_Rate,

    COUNTIF(Flag_OOS_Activo = 'OOS_ACTIVO') AS Tiendas_OOS_Activo,
    AVG(Costo_Unit) AS Costo_Unit,
    AVG(Precio_Venta) AS Precio_Venta,
    CASE
      WHEN SUM(COALESCE(OH_Total, 0)) <= 0 THEN 'OOS'
      WHEN SUM(COALESCE(OH_Total, 0)) BETWEEN 1 AND 5 THEN 'Critico (<6)'
      WHEN SUM(COALESCE(OH_Total, 0)) BETWEEN 6 AND 20 THEN 'Bajo (6-20)'
      ELSE 'OK'
    END AS Semaforo_OH,
    ANY_VALUE(Fecha_Corte) AS Fecha_Corte
  FROM inventario_club
  GROUP BY Item_Nbr
),
click_raw AS (
  SELECT
    DATE(s.sales_order_detail_order_created_date) AS Fecha,
    SAFE_CAST(s.sales_order_detail_item_id_short AS INT64) AS Item_Nbr,
    SAFE_CAST(s.sales_order_detail_commercial_sale_qty_base AS FLOAT64) AS Piezas,
    SAFE_CAST(s.sales_order_detail_net_paid_orders_wo_shipping_amount_1 AS FLOAT64) AS Pesos
  FROM `wmt-mx-dl-controlledmgzn-prod.ecom.Sams_Ventas` s
  WHERE DATE(s.sales_order_detail_order_created_date) BETWEEN fy25_ini AND fecha_diaria_fin
    AND s.sales_order_detail_commercial_sale_qty_base > 0
    AND s.sales_order_detail_item_id_short IS NOT NULL
),
click_item AS (
  SELECT
    Item_Nbr,
    COALESCE(SUM(IF(Fecha BETWEEN fy25_ini AND fy25_fin, Pesos, 0)), 0) AS Click_Pesos_FY2025,
    COALESCE(SUM(IF(Fecha BETWEEN fy25_ini AND fy25_fin, Piezas, 0)), 0) AS Click_Pzas_FY2025,
    COALESCE(SUM(IF(Fecha BETWEEN fy26_ini AND fecha_corte, Pesos, 0)), 0) AS Click_Pesos_FY2026,
    COALESCE(SUM(IF(Fecha BETWEEN fy26_ini AND fecha_corte, Piezas, 0)), 0) AS Click_Pzas_FY2026,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-01', Pesos, 0)), 0) AS Click_Pesos_2026_11_01,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-01', Piezas, 0)), 0) AS Click_Pzas_2026_11_01,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-02', Pesos, 0)), 0) AS Click_Pesos_2026_11_02,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-02', Piezas, 0)), 0) AS Click_Pzas_2026_11_02,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-03', Pesos, 0)), 0) AS Click_Pesos_2026_11_03,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-03', Piezas, 0)), 0) AS Click_Pzas_2026_11_03,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-04', Pesos, 0)), 0) AS Click_Pesos_2026_11_04,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-04', Piezas, 0)), 0) AS Click_Pzas_2026_11_04,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-05', Pesos, 0)), 0) AS Click_Pesos_2026_11_05,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-05', Piezas, 0)), 0) AS Click_Pzas_2026_11_05,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-06', Pesos, 0)), 0) AS Click_Pesos_2026_11_06,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-06', Piezas, 0)), 0) AS Click_Pzas_2026_11_06,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-07', Pesos, 0)), 0) AS Click_Pesos_2026_11_07,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-07', Piezas, 0)), 0) AS Click_Pzas_2026_11_07,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-08', Pesos, 0)), 0) AS Click_Pesos_2026_11_08,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-08', Piezas, 0)), 0) AS Click_Pzas_2026_11_08,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-09', Pesos, 0)), 0) AS Click_Pesos_2026_11_09,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-09', Piezas, 0)), 0) AS Click_Pzas_2026_11_09,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-10', Pesos, 0)), 0) AS Click_Pesos_2026_11_10,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-10', Piezas, 0)), 0) AS Click_Pzas_2026_11_10,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-11', Pesos, 0)), 0) AS Click_Pesos_2026_11_11,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-11', Piezas, 0)), 0) AS Click_Pzas_2026_11_11,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-12', Pesos, 0)), 0) AS Click_Pesos_2026_11_12,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-12', Piezas, 0)), 0) AS Click_Pzas_2026_11_12,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-13', Pesos, 0)), 0) AS Click_Pesos_2026_11_13,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-13', Piezas, 0)), 0) AS Click_Pzas_2026_11_13,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-14', Pesos, 0)), 0) AS Click_Pesos_2026_11_14,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-14', Piezas, 0)), 0) AS Click_Pzas_2026_11_14,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-15', Pesos, 0)), 0) AS Click_Pesos_2026_11_15,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-15', Piezas, 0)), 0) AS Click_Pzas_2026_11_15,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-16', Pesos, 0)), 0) AS Click_Pesos_2026_11_16,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-16', Piezas, 0)), 0) AS Click_Pzas_2026_11_16,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-17', Pesos, 0)), 0) AS Click_Pesos_2026_11_17,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-17', Piezas, 0)), 0) AS Click_Pzas_2026_11_17,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-18', Pesos, 0)), 0) AS Click_Pesos_2026_11_18,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-18', Piezas, 0)), 0) AS Click_Pzas_2026_11_18,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-19', Pesos, 0)), 0) AS Click_Pesos_2026_11_19,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-19', Piezas, 0)), 0) AS Click_Pzas_2026_11_19,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-20', Pesos, 0)), 0) AS Click_Pesos_2026_11_20,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-20', Piezas, 0)), 0) AS Click_Pzas_2026_11_20,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-21', Pesos, 0)), 0) AS Click_Pesos_2026_11_21,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-21', Piezas, 0)), 0) AS Click_Pzas_2026_11_21,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-22', Pesos, 0)), 0) AS Click_Pesos_2026_11_22,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-22', Piezas, 0)), 0) AS Click_Pzas_2026_11_22,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-23', Pesos, 0)), 0) AS Click_Pesos_2026_11_23,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-23', Piezas, 0)), 0) AS Click_Pzas_2026_11_23,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-24', Pesos, 0)), 0) AS Click_Pesos_2026_11_24,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-24', Piezas, 0)), 0) AS Click_Pzas_2026_11_24,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-25', Pesos, 0)), 0) AS Click_Pesos_2026_11_25,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-25', Piezas, 0)), 0) AS Click_Pzas_2026_11_25,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-26', Pesos, 0)), 0) AS Click_Pesos_2026_11_26,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-26', Piezas, 0)), 0) AS Click_Pzas_2026_11_26,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-27', Pesos, 0)), 0) AS Click_Pesos_2026_11_27,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-27', Piezas, 0)), 0) AS Click_Pzas_2026_11_27,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-28', Pesos, 0)), 0) AS Click_Pesos_2026_11_28,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-28', Piezas, 0)), 0) AS Click_Pzas_2026_11_28,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-29', Pesos, 0)), 0) AS Click_Pesos_2026_11_29,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-29', Piezas, 0)), 0) AS Click_Pzas_2026_11_29,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-30', Pesos, 0)), 0) AS Click_Pesos_2026_11_30,
    COALESCE(SUM(IF(Fecha = DATE '2026-11-30', Piezas, 0)), 0) AS Click_Pzas_2026_11_30
  FROM click_raw
  GROUP BY Item_Nbr
)
SELECT
  -- FULL OUTER JOIN incorpora también ítems con venta pero sin inventario.
  COALESCE(i.Item_Nbr, c.Item_Nbr) AS Item_Nbr,
  i.* EXCEPT (Item_Nbr),
  COALESCE(c.Click_Pesos_FY2025, 0) AS Click_Pesos_FY2025,
  COALESCE(c.Click_Pzas_FY2025, 0) AS Click_Pzas_FY2025,
  COALESCE(c.Click_Pesos_FY2026, 0) AS Click_Pesos_FY2026,
  COALESCE(c.Click_Pzas_FY2026, 0) AS Click_Pzas_FY2026,
  COALESCE(c.Click_Pesos_2026_11_01, 0) AS Click_Pesos_2026_11_01, COALESCE(c.Click_Pzas_2026_11_01, 0) AS Click_Pzas_2026_11_01, COALESCE(c.Click_Pesos_2026_11_02, 0) AS Click_Pesos_2026_11_02, COALESCE(c.Click_Pzas_2026_11_02, 0) AS Click_Pzas_2026_11_02, COALESCE(c.Click_Pesos_2026_11_03, 0) AS Click_Pesos_2026_11_03, COALESCE(c.Click_Pzas_2026_11_03, 0) AS Click_Pzas_2026_11_03, COALESCE(c.Click_Pesos_2026_11_04, 0) AS Click_Pesos_2026_11_04, COALESCE(c.Click_Pzas_2026_11_04, 0) AS Click_Pzas_2026_11_04, COALESCE(c.Click_Pesos_2026_11_05, 0) AS Click_Pesos_2026_11_05, COALESCE(c.Click_Pzas_2026_11_05, 0) AS Click_Pzas_2026_11_05, COALESCE(c.Click_Pesos_2026_11_06, 0) AS Click_Pesos_2026_11_06, COALESCE(c.Click_Pzas_2026_11_06, 0) AS Click_Pzas_2026_11_06, COALESCE(c.Click_Pesos_2026_11_07, 0) AS Click_Pesos_2026_11_07, COALESCE(c.Click_Pzas_2026_11_07, 0) AS Click_Pzas_2026_11_07, COALESCE(c.Click_Pesos_2026_11_08, 0) AS Click_Pesos_2026_11_08, COALESCE(c.Click_Pzas_2026_11_08, 0) AS Click_Pzas_2026_11_08, COALESCE(c.Click_Pesos_2026_11_09, 0) AS Click_Pesos_2026_11_09, COALESCE(c.Click_Pzas_2026_11_09, 0) AS Click_Pzas_2026_11_09, COALESCE(c.Click_Pesos_2026_11_10, 0) AS Click_Pesos_2026_11_10, COALESCE(c.Click_Pzas_2026_11_10, 0) AS Click_Pzas_2026_11_10, COALESCE(c.Click_Pesos_2026_11_11, 0) AS Click_Pesos_2026_11_11, COALESCE(c.Click_Pzas_2026_11_11, 0) AS Click_Pzas_2026_11_11, COALESCE(c.Click_Pesos_2026_11_12, 0) AS Click_Pesos_2026_11_12, COALESCE(c.Click_Pzas_2026_11_12, 0) AS Click_Pzas_2026_11_12, COALESCE(c.Click_Pesos_2026_11_13, 0) AS Click_Pesos_2026_11_13, COALESCE(c.Click_Pzas_2026_11_13, 0) AS Click_Pzas_2026_11_13, COALESCE(c.Click_Pesos_2026_11_14, 0) AS Click_Pesos_2026_11_14, COALESCE(c.Click_Pzas_2026_11_14, 0) AS Click_Pzas_2026_11_14, COALESCE(c.Click_Pesos_2026_11_15, 0) AS Click_Pesos_2026_11_15, COALESCE(c.Click_Pzas_2026_11_15, 0) AS Click_Pzas_2026_11_15, COALESCE(c.Click_Pesos_2026_11_16, 0) AS Click_Pesos_2026_11_16, COALESCE(c.Click_Pzas_2026_11_16, 0) AS Click_Pzas_2026_11_16, COALESCE(c.Click_Pesos_2026_11_17, 0) AS Click_Pesos_2026_11_17, COALESCE(c.Click_Pzas_2026_11_17, 0) AS Click_Pzas_2026_11_17, COALESCE(c.Click_Pesos_2026_11_18, 0) AS Click_Pesos_2026_11_18, COALESCE(c.Click_Pzas_2026_11_18, 0) AS Click_Pzas_2026_11_18, COALESCE(c.Click_Pesos_2026_11_19, 0) AS Click_Pesos_2026_11_19, COALESCE(c.Click_Pzas_2026_11_19, 0) AS Click_Pzas_2026_11_19, COALESCE(c.Click_Pesos_2026_11_20, 0) AS Click_Pesos_2026_11_20, COALESCE(c.Click_Pzas_2026_11_20, 0) AS Click_Pzas_2026_11_20, COALESCE(c.Click_Pesos_2026_11_21, 0) AS Click_Pesos_2026_11_21, COALESCE(c.Click_Pzas_2026_11_21, 0) AS Click_Pzas_2026_11_21, COALESCE(c.Click_Pesos_2026_11_22, 0) AS Click_Pesos_2026_11_22, COALESCE(c.Click_Pzas_2026_11_22, 0) AS Click_Pzas_2026_11_22, COALESCE(c.Click_Pesos_2026_11_23, 0) AS Click_Pesos_2026_11_23, COALESCE(c.Click_Pzas_2026_11_23, 0) AS Click_Pzas_2026_11_23, COALESCE(c.Click_Pesos_2026_11_24, 0) AS Click_Pesos_2026_11_24, COALESCE(c.Click_Pzas_2026_11_24, 0) AS Click_Pzas_2026_11_24, COALESCE(c.Click_Pesos_2026_11_25, 0) AS Click_Pesos_2026_11_25, COALESCE(c.Click_Pzas_2026_11_25, 0) AS Click_Pzas_2026_11_25, COALESCE(c.Click_Pesos_2026_11_26, 0) AS Click_Pesos_2026_11_26, COALESCE(c.Click_Pzas_2026_11_26, 0) AS Click_Pzas_2026_11_26, COALESCE(c.Click_Pesos_2026_11_27, 0) AS Click_Pesos_2026_11_27, COALESCE(c.Click_Pzas_2026_11_27, 0) AS Click_Pzas_2026_11_27, COALESCE(c.Click_Pesos_2026_11_28, 0) AS Click_Pesos_2026_11_28, COALESCE(c.Click_Pzas_2026_11_28, 0) AS Click_Pzas_2026_11_28, COALESCE(c.Click_Pesos_2026_11_29, 0) AS Click_Pesos_2026_11_29, COALESCE(c.Click_Pzas_2026_11_29, 0) AS Click_Pzas_2026_11_29, COALESCE(c.Click_Pesos_2026_11_30, 0) AS Click_Pesos_2026_11_30, COALESCE(c.Click_Pzas_2026_11_30, 0) AS Click_Pzas_2026_11_30
FROM inventario_item i
FULL OUTER JOIN click_item c USING (Item_Nbr)
ORDER BY i.OOS_Item_Club_Count DESC, i.OH_Total ASC;
