-- ============================================================
-- query_margen_inicial_sostenido_diario_template.sql
-- NUEVO (08-sep-2026) -- pedido explicito de Alberto: agregar 2
-- metricas nuevas (Margen Inicial y Margen Sostenido) a historico_app,
-- usando como referencia "W2 - Margen pendiente arreglar.sql" (version
-- Sam's ya migrada de "W2 - MArgen inicial y Sostenido.sql", que era
-- de Walmart Autoservicios y no corria en Sam's).
--
-- DIFERENCIA CLAVE vs la referencia: el archivo de referencia agrega
-- directo a Categoria/Subcategoria/Mes (nivel mas alto). Aqui se
-- necesita ITEM x FECHA (mismo grano que query_diario_raw_template.sql)
-- para que encaje con el resto de historico_app (Categoria/Subcategoria/
-- Item son todos roll-ups del mismo grano base). Confirmado con
-- bigquery-explorer (schema, sin costo) que ambas tablas SI traen
-- desglose por dia de semana (SAT_QTY..FRI_QTY / SAT_ITEM_QTY..
-- FRI_ITEM_QTY) -- se puede usar el MISMO patron de multiplicador de
-- CALENDAR_DAY que ya usa query_diario_raw_template.sql para
-- SKU_DLY_POS.
--
-- MARGEN INICIAL (Netships) -- wmt-edw-prod.MX_WC_VM.WEEKLY_STORE_SHIPS:
--   SHIP_COST y SELL_PRICE son UN VALOR POR SEMANA (constante, igual
--   que COST/SELL_PRICE en SKU_DLY_POS) -- se multiplican por las
--   piezas de CADA DIA para prorratear. Igual que en la referencia:
--   SELL_PRICE sustituye a RETAIL_AMT (que no existe en Sam's) --
--   PENDIENTE DE VALIDAR CON NEGOCIO si es equivalente semantico
--   (ver cabecera de W2 - Margen pendiente arreglar.sql).
--   Margen Inicial % = (Netships_Retail - Netships_Costo) / Netships_Retail
--
-- MARGEN SOSTENIDO (MUMD) -- wmt-edw-prod.MX_WC_VM.SKU_TY_DLY_MUMD:
--   *_PRE_TOT_RETL / *_CUR_TOT_RETL / *_ITEM_QTY SI vienen desglosados
--   por dia de semana (1:1 con Walmart, confirmado por schema). El
--   delta (PRE - CUR) es el impacto en $ retail de cada evento de
--   cambio de precio -- positivo si fue una REBAJA (retail bajo),
--   negativo si fue un ALZA. Se separa por EVENT_ID en MD (rebaja) vs
--   MU (alza) usando los MISMOS arrays de la referencia.
--   Margen Sostenido = Margen Inicial ajustado por estos deltas
--   acumulados (ver db.py para la formula final).
--
-- COSTO: SIN VALIDAR TODAVIA -- este template esta pensado para
-- correrse PRIMERO en un rango chico (2-3 dias, Abarrotes) para medir
-- GB reales antes de comprometer el historico completo 2025-01-01 a
-- hoy (mismo patron de precaucion que se uso para migrar a diario/
-- costo real, ver README.md de historico_app).
-- ============================================================

DECLARE date_ini DATE DEFAULT DATE '{DATE_INI}';
DECLARE date_fin DATE DEFAULT DATE '{DATE_FIN}';

-- Mismos arrays que "W2 - Margen pendiente arreglar.sql" (SKU_TY_DLY_MUMD.EVENT_ID)
DECLARE md_event_ids ARRAY<INT64> DEFAULT [
  1001,1002,1003,1004,1100,1101,1201,1202,1300,1305,1401,1402,1500,
  1505,1515,1516,1517,1518,1519,1521,1600,1700,1804,1805,1814
];
DECLARE mu_event_ids ARRAY<INT64> DEFAULT [
  1815,1816,1821,5001,5002,5003,5004,5100,5101,5201,5202,5300,5305,
  5401,5402,5500,5505,5515,5516,5518,5519,5600,5700,5804,5805,5816,
  5705,5811
];

WITH

-- ---- Margen Inicial (Netships) -------------------------------------
cte_netships_diario AS (
  SELECT
    a.ITEM_NBR,
    d.gregorian_date AS Fecha,
    ( a.SAT_QTY * d.sat_mult + a.SUN_QTY * d.sun_mult
    + a.MON_QTY * d.mon_mult + a.TUE_QTY * d.tue_mult
    + a.WED_QTY * d.wed_mult + a.THU_QTY * d.thu_mult
    + a.FRI_QTY * d.fri_mult )        AS piezas_dia,
    a.SHIP_COST,
    a.SELL_PRICE
  FROM `wmt-edw-prod.MX_WC_VM.WEEKLY_STORE_SHIPS` a
  INNER JOIN `wmt-edw-prod.MX_WM_VM.CALENDAR_DAY` d ON a.WM_YR_WK = d.wm_yr_wk
  WHERE d.gregorian_date BETWEEN date_ini AND date_fin
),
cte_netships_agg AS (
  SELECT
    b.Old_NBR         AS ITEM_NBR,
    v.Fecha,
    SUM(v.piezas_dia)                    AS Netships_Piezas,
    SUM(v.piezas_dia * v.SHIP_COST)      AS Netships_Costo_x_Pzas,
    SUM(v.piezas_dia * v.SELL_PRICE)     AS Netships_Retail_x_Pzas
  FROM cte_netships_diario v
  INNER JOIN `wmt-edw-prod.MX_WC_VM.ITEM_DESC` b ON v.ITEM_NBR = b.ITEM_NBR
  GROUP BY b.Old_NBR, v.Fecha
  HAVING SUM(v.piezas_dia) <> 0
),

-- ---- Margen Sostenido (MUMD) ----------------------------------------
cte_mumd_diario AS (
  SELECT
    a.ITEM_NBR,
    d.gregorian_date AS Fecha,
    a.EVENT_ID,
    ( a.SAT_ITEM_QTY * d.sat_mult + a.SUN_ITEM_QTY * d.sun_mult
    + a.MON_ITEM_QTY * d.mon_mult + a.TUE_ITEM_QTY * d.tue_mult
    + a.WED_ITEM_QTY * d.wed_mult + a.THU_ITEM_QTY * d.thu_mult
    + a.FRI_ITEM_QTY * d.fri_mult )      AS piezas_dia,
    ( a.SAT_PRE_TOT_RETL * d.sat_mult + a.SUN_PRE_TOT_RETL * d.sun_mult
    + a.MON_PRE_TOT_RETL * d.mon_mult + a.TUE_PRE_TOT_RETL * d.tue_mult
    + a.WED_PRE_TOT_RETL * d.wed_mult + a.THU_PRE_TOT_RETL * d.thu_mult
    + a.FRI_PRE_TOT_RETL * d.fri_mult )  AS retail_pre_dia,
    ( a.SAT_CUR_TOT_RETL * d.sat_mult + a.SUN_CUR_TOT_RETL * d.sun_mult
    + a.MON_CUR_TOT_RETL * d.mon_mult + a.TUE_CUR_TOT_RETL * d.tue_mult
    + a.WED_CUR_TOT_RETL * d.wed_mult + a.THU_CUR_TOT_RETL * d.thu_mult
    + a.FRI_CUR_TOT_RETL * d.fri_mult )  AS retail_cur_dia
  FROM `wmt-edw-prod.MX_WC_VM.SKU_TY_DLY_MUMD` a
  INNER JOIN `wmt-edw-prod.MX_WM_VM.CALENDAR_DAY` d ON a.WM_YR_WK = d.wm_yr_wk
  WHERE d.gregorian_date BETWEEN date_ini AND date_fin
),
cte_mumd_agg AS (
  SELECT
    b.Old_NBR AS ITEM_NBR,
    v.Fecha,
    SUM(v.piezas_dia)                                                         AS MUMD_Piezas,
    SUM(v.retail_pre_dia - v.retail_cur_dia)                                  AS MUMD_Retail_Delta,
    SUM(IF(v.EVENT_ID IN UNNEST(md_event_ids), v.retail_pre_dia - v.retail_cur_dia, 0)) AS MD_Retail_Delta,
    SUM(IF(v.EVENT_ID IN UNNEST(mu_event_ids), v.retail_pre_dia - v.retail_cur_dia, 0)) AS MU_Retail_Delta
  FROM cte_mumd_diario v
  INNER JOIN `wmt-edw-prod.MX_WC_VM.ITEM_DESC` b ON v.ITEM_NBR = b.ITEM_NBR
  GROUP BY b.Old_NBR, v.Fecha
  HAVING SUM(v.piezas_dia) <> 0 OR SUM(v.retail_pre_dia - v.retail_cur_dia) <> 0
),

cte_dim_item AS (
  SELECT DISTINCT
    b.Old_NBR          AS ITEM_NBR,
    b.PRIMARY_DESC     AS ITEM_DESC_1,
    b.CATEGORY_NBR     AS CAT_NBR,
    cat.Categoria      AS CAT_NOMBRE,
    b.SUB_CATEGORY_NBR AS SUBCAT_NBR,
    cat.Sub_Categoria  AS SUBCAT_NOMBRE
  FROM `wmt-edw-prod.MX_WC_VM.ITEM_DESC` b
  LEFT JOIN `wmt-mx-dl-controlledmgzn-prod.Black_Bird.Catalogo_Cat_Subcat` AS cat
    ON  SAFE_CAST(cat.Categoria_NBR AS INT64) = b.CATEGORY_NBR
    AND SAFE_CAST(cat.Sub_Categoria_Code AS INT64) = b.SUB_CATEGORY_NBR
  WHERE b.TYPE_CODE IN ('22', '20')
)

-- ============================================================
-- Salida: Fecha x Item con Margen Inicial (netships) y Margen
-- Sostenido (mumd) -- pensado para JOIN posterior (Fecha+ITEM_NBR) con
-- el output de query_diario_raw_template.sql en el pull combinado.
-- ============================================================
SELECT
  COALESCE(n.Fecha, m.Fecha)         AS Fecha,
  COALESCE(n.ITEM_NBR, m.ITEM_NBR)   AS ITEM_NBR,
  d.CAT_NBR, d.CAT_NOMBRE, d.SUBCAT_NBR, d.SUBCAT_NOMBRE, d.ITEM_DESC_1,
  COALESCE(n.Netships_Piezas, 0)         AS Netships_Piezas,
  COALESCE(n.Netships_Costo_x_Pzas, 0)   AS Netships_Costo_x_Pzas,
  COALESCE(n.Netships_Retail_x_Pzas, 0)  AS Netships_Retail_x_Pzas,
  COALESCE(m.MUMD_Piezas, 0)             AS MUMD_Piezas,
  COALESCE(m.MUMD_Retail_Delta, 0)       AS MUMD_Retail_Delta,
  COALESCE(m.MD_Retail_Delta, 0)         AS MD_Retail_Delta,
  COALESCE(m.MU_Retail_Delta, 0)         AS MU_Retail_Delta
FROM cte_netships_agg n
FULL OUTER JOIN cte_mumd_agg m
  ON n.Fecha = m.Fecha AND n.ITEM_NBR = m.ITEM_NBR
JOIN cte_dim_item d
  ON COALESCE(n.ITEM_NBR, m.ITEM_NBR) = d.ITEM_NBR
WHERE d.CAT_NBR IN UNNEST(@cat_filter)
