# Compartir la rutina W9 de inventarios

El archivo principal es `main.py`. La rutina actualiza con Excel COM únicamente:

- `Inventarios x Item.xlsx`

`Inventarios x Item dinamico.xlsx` no forma parte de la salida productiva.
`Detalle Inventarios.xlsx` queda fuera de esta actualización porque sus
conexiones SharePoint antiguas pueden bloquear Excel COM.

## Requisitos

- Windows.
- Microsoft Excel de escritorio instalado.
- Acceso a OneDrive/E-Catman y al CSV DSV.
- Python 3.11+ y `uv`.

## Preparación en otra computadora

1. Copiar esta carpeta completa, **sin** la carpeta `backups` si se quiere reducir el tamaño.
2. Copiar `config.example.json` a `config.json`.
3. Editar `config.json` y cambiar `base_dir` por la ruta local de la carpeta `E-Catman`.
4. Confirmar que existan `base_dir/Inventarios` y `base_dir/DSV`.
5. Abrir PowerShell en esta carpeta y ejecutar:

```powershell
uv venv
uv pip install -r requirements.txt --index-url https://pypi.ci.artifacts.walmart.com/artifactory/api/pypi/external-pypi/simple --allow-insecure-host pypi.ci.artifacts.walmart.com
.venv\Scripts\python.exe main.py
```

La rutina crea respaldos en `backups` antes de modificar los libros. El resultado y los errores quedan en `run.log`.

## Ejecución automática opcional

Después de probar una ejecución manual:

```powershell
.venv\Scripts\python.exe setup_scheduler.py install
.venv\Scripts\python.exe setup_scheduler.py query
```

Para ejecutarla inmediatamente mediante Task Scheduler:

```powershell
.venv\Scripts\python.exe setup_scheduler.py run
```

No compartir credenciales, archivos con datos sensibles ni `config.json` si contiene rutas internas. Cada usuario debe tener sus propios permisos de OneDrive/SharePoint y su propio `config.json`.
