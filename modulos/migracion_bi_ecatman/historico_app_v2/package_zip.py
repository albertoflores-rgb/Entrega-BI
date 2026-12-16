"""Empaqueta historico_app_v2/ en un .zip listo para compartir con
alguien que no tiene nada instalado -- ver README.md, seccion
'Compartir esta app'. Incluye SOLO lo que INICIAR_MINI_APP.bat
necesita (app.py, db.py, el .parquet, scripts de refresh, .sql,
README, static/) -- deja afuera CSVs sueltos de analisis ad-hoc que no
usa la app, y nunca incluye .venv/ (se regenera solo del lado de quien
lo reciba).

Usado por refresh_and_package.py (rutina semanal) y tambien se puede
correr suelto para reempaquetar sin tocar BigQuery:
    .venv\\Scripts\\python.exe package_zip.py
"""
from __future__ import annotations
import shutil
import zipfile
from pathlib import Path

APP_DIR = Path(__file__).parent
WORKSPACE_DIR = APP_DIR.parent.parent.parent  # .../puppy_workspace
ZIP_OUT = WORKSPACE_DIR / "historico_app_v2_para_compartir.zip"

FILES_TO_INCLUDE = [
    "app.py", "db.py", "historico_diario_combined.parquet", "INICIAR_MINI_APP.bat",
    "pull_data.py", "pull_margen_todos_deptos.py", "query_diario_raw_template.sql",
    "query_margen_inicial_sostenido_diario_template.sql", "README.md", "requirements.txt",
    "teams_config.py", "_merge_margen.py",
    "static/app.js", "static/index.html",
]


def build_zip(zip_out: Path = ZIP_OUT) -> Path:
    tmp_zip = zip_out.with_suffix(".tmp.zip")
    tmp_zip.unlink(missing_ok=True)

    with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel_path in FILES_TO_INCLUDE:
            src = APP_DIR / rel_path
            if not src.exists():
                raise FileNotFoundError(f"Falta '{rel_path}' -- no se puede empaquetar sin el.")
            zf.write(src, arcname=f"historico_app_v2/{rel_path}")

    zip_out.unlink(missing_ok=True)
    shutil.move(str(tmp_zip), str(zip_out))
    return zip_out


if __name__ == "__main__":
    out = build_zip()
    size_mb = out.stat().st_size / (1024 ** 2)
    print(f"Zip reconstruido: {out} ({size_mb:.1f} MB)")
