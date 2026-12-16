WITH raw_global AS (
  -- Universo completo SAMS-MX: sin filtro de categoría ni universo Abarrotes.
  SELECT ds, visit_id, visit_page_nbr, chnl_txt, page_nm, is_atc
  FROM `wmt-intl-cons-mx-users.adhoc_users.adobe_abarrotes_item_hits_20261012`
  WHERE ds BETWEEN DATE '2025-01-01' AND DATE '2026-10-12'
),
global_metrics AS (
  SELECT
    SAFE_DIVIDE(COUNT(DISTINCT IF(ds BETWEEN DATE '2026-01-01' AND DATE '2026-10-12' AND is_atc, visit_id, NULL)), COUNT(DISTINCT IF(ds BETWEEN DATE '2026-01-01' AND DATE '2026-10-12' AND page_nm = 'productPage:productPage' AND chnl_txt = 'productPage', visit_id, NULL))) * 100 AS atc_pct_ytd,
    SAFE_DIVIDE(COUNT(DISTINCT IF(ds BETWEEN DATE '2026-10-01' AND DATE '2026-10-12' AND is_atc, visit_id, NULL)), COUNT(DISTINCT IF(ds BETWEEN DATE '2026-10-01' AND DATE '2026-10-12' AND page_nm = 'productPage:productPage' AND chnl_txt = 'productPage', visit_id, NULL))) * 100 AS atc_pct_mtd,
    SAFE_DIVIDE(COUNT(DISTINCT IF(ds BETWEEN DATE '2026-10-06' AND DATE '2026-10-12' AND is_atc, visit_id, NULL)), COUNT(DISTINCT IF(ds BETWEEN DATE '2026-10-06' AND DATE '2026-10-12' AND page_nm = 'productPage:productPage' AND chnl_txt = 'productPage', visit_id, NULL))) * 100 AS atc_pct_l7d
  FROM raw_global
),
global_bounce AS (
  SELECT
    SAFE_DIVIDE(COUNTIF(ds BETWEEN DATE '2026-01-01' AND DATE '2026-10-12' AND has_entry AND max_page_nbr = 1), COUNTIF(ds BETWEEN DATE '2026-01-01' AND DATE '2026-10-12' AND has_entry)) * 100 AS bounce_rate_ytd,
    SAFE_DIVIDE(COUNTIF(ds BETWEEN DATE '2026-10-01' AND DATE '2026-10-12' AND has_entry AND max_page_nbr = 1), COUNTIF(ds BETWEEN DATE '2026-10-01' AND DATE '2026-10-12' AND has_entry)) * 100 AS bounce_rate_mtd,
    SAFE_DIVIDE(COUNTIF(ds BETWEEN DATE '2026-10-06' AND DATE '2026-10-12' AND has_entry AND max_page_nbr = 1), COUNTIF(ds BETWEEN DATE '2026-10-06' AND DATE '2026-10-12' AND has_entry)) * 100 AS bounce_rate_l7d
  FROM (
    SELECT ds, visit_id, MAX(visit_page_nbr) AS max_page_nbr,
      COUNTIF(visit_page_nbr = 1) > 0 AS has_entry
    FROM raw_global
    GROUP BY ds, visit_id
  )
),
metrics AS (
  SELECT
    item_nbr AS Item_Nbr,
    COUNTIF(ds BETWEEN DATE '2026-01-01' AND DATE '2026-10-12' AND chnl_txt = 'searchResults') AS impressions_search_ytd,
    COUNTIF(ds BETWEEN DATE '2025-01-01' AND DATE '2025-10-12' AND chnl_txt = 'searchResults') AS impressions_search_ytd_ly,
    COUNTIF(ds BETWEEN DATE '2026-10-01' AND DATE '2026-10-12' AND chnl_txt = 'searchResults') AS impressions_search_mtd,
    COUNTIF(ds BETWEEN DATE '2025-10-01' AND DATE '2025-10-12' AND chnl_txt = 'searchResults') AS impressions_search_mtd_ly,
    COUNTIF(ds BETWEEN DATE '2026-10-06' AND DATE '2026-10-12' AND chnl_txt = 'searchResults') AS impressions_search_l7d,
    COUNTIF(ds BETWEEN DATE '2025-10-06' AND DATE '2025-10-12' AND chnl_txt = 'searchResults') AS impressions_search_l7d_ly
  FROM `wmt-intl-cons-mx-users.adhoc_users.adobe_abarrotes_item_hits_20261012`
  GROUP BY item_nbr
)
SELECT
  m.*,
  g.atc_pct_ytd, CAST(NULL AS FLOAT64) AS atc_pct_ytd_ly,
  g.atc_pct_mtd, CAST(NULL AS FLOAT64) AS atc_pct_mtd_ly,
  g.atc_pct_l7d, CAST(NULL AS FLOAT64) AS atc_pct_l7d_ly,
  b.bounce_rate_ytd, CAST(NULL AS FLOAT64) AS bounce_rate_ytd_ly,
  b.bounce_rate_mtd, CAST(NULL AS FLOAT64) AS bounce_rate_mtd_ly,
  b.bounce_rate_l7d, CAST(NULL AS FLOAT64) AS bounce_rate_l7d_ly
FROM metrics m
CROSS JOIN global_metrics g
CROSS JOIN global_bounce b
ORDER BY Item_Nbr
