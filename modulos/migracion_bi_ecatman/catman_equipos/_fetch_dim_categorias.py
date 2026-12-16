"""Fetch de la lista completa y autoritativa de categorias (universo
Total Departamentos) desde la tabla dimension real que usa el JOIN de
Cat_Desc en query_item_total_template.sql:
    wmt-mx-dl-controlledmgzn-prod.Black_Bird.Catalogo_Cat_Compradores (alias `e`)
    JOIN ON b.CATEGORY_NBR = e.DEPT_NBR

Es una tabla dimension pequena (no las tablas de hechos de ventas/
inventario), asi que el costo de este query es minimo/insignificante
comparado con el query combinado principal.

NOTA (04-sep-2026): antes vivia en wmt-edw-sandbox.Black_Bird -- se
cambio a wmt-mx-dl-controlledmgzn-prod porque wmt-edw-sandbox requiere
un AD group especial (gcp-edw-sandbox-user) que no todo el equipo
tiene, mientras que wmt-mx-dl-controlledmgzn-prod ya es accesible para
todos. Confirmado con bigquery-explorer: mismo dataset/tabla/schema/
datos, 1:1, en el proyecto nuevo.
"""
from google.cloud import bigquery

PROJECT = "wmt-intl-cons-mx-users"

SQL = """
SELECT DISTINCT
  DEPT_NBR AS Cat_Nbr,
  CATDESC AS Cat_Desc,
  DIVISION AS Departamento
FROM `wmt-mx-dl-controlledmgzn-prod.Black_Bird.Catalogo_Cat_Compradores`
WHERE DEPT_NBR IS NOT NULL
ORDER BY Cat_Nbr
"""

client = bigquery.Client(project=PROJECT)

# Dry run primero para confirmar costo real antes de ejecutar.
dry_job = client.query(SQL, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
print(f"Dry run -- bytes a procesar: {dry_job.total_bytes_processed:,} ({dry_job.total_bytes_processed/1e6:.3f} MB)")

job = client.query(SQL, project=PROJECT)
df = job.to_dataframe()
print(f"Filas: {len(df)}")
print(f"Bytes billed real: {job.total_bytes_billed:,} ({job.total_bytes_billed/1e6:.3f} MB)")

df.to_csv("catman_equipos/dim_categorias_todas.csv", index=False, encoding="utf-8-sig")
cats = sorted(int(x) for x in df["Cat_Nbr"].dropna().unique().tolist())
print(f"Total categorias distintas: {len(cats)}")
print("LISTA:", cats)
for _, r in df.sort_values("Cat_Nbr").iterrows():
    print(int(r["Cat_Nbr"]), "|", r["Cat_Desc"], "|", r["Departamento"])
