import sys
from google.cloud import bigquery

PROJECT = "wmt-intl-cons-mx-users"
SQL_PATH = r"C:\Users\a0f07dn\Downloads\Venta_Com_Promociones.sql"
OUT_CSV = r"C:\Users\a0f07dn\Downloads\Venta_Com_Promociones.csv"

with open(SQL_PATH, "r", encoding="utf-8") as f:
    sql = f.read()

client = bigquery.Client(project=PROJECT)
print("Ejecutando query contra", PROJECT, "...")
job = client.query(sql, project=PROJECT)
df = job.to_dataframe()
print("Filas:", len(df))
print(df.columns.tolist())
df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")
print("Guardado en", OUT_CSV)
print("Bytes procesados:", job.total_bytes_processed)
