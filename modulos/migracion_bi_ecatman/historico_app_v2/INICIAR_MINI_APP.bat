@echo off
REM ============================================================
REM INICIAR_MINI_APP.bat -- [v2] Historico Diario 2025+2026, Todo el Negocio
REM (FastAPI + DuckDB). Lanzador AUTOSUFICIENTE: pensado para correr
REM en una laptop que NO tiene nada instalado todavia (ni uv, ni
REM Python, ni las dependencias). Verifica cada requisito y lo
REM instala solo cuando falta -- no requiere permisos de admin.
REM Doble-click desde esta carpeta para correr.
REM ============================================================
setlocal enabledelayedexpansion
cd /d "%~dp0"

REM Fuerza a "uv" a COPIAR archivos en vez de usar hardlinks al instalar
REM paquetes. Por default uv usa hardlinks desde su cache (mas rapido),
REM pero eso truena con "os error 396" si esta carpeta vive dentro de
REM OneDrive/carpetas sincronizadas en la nube (Escritorio/Documentos
REM redirigidos a OneDrive es el default en muchas laptops de Walmart) --
REM OneDrive no soporta hardlinks sobre sus archivos placeholder. Copiar
REM es un poco mas lento pero siempre funciona, sin importar donde se
REM descomprima esta carpeta.
set "UV_LINK_MODE=copy"

echo ============================================================
echo   [v2] Historico Diario + YTD -- Todo el Negocio E-Catman (Margen Inicial/Sostenido)
echo ============================================================
echo.

REM ---------------------------------------------------------------
REM [1/6] uv -- gestor de Python/paquetes. Si no esta, se auto-instala.
REM       uv tambien descarga su propio Python aislado si hace falta,
REM       asi que NO hace falta instalar Python por separado.
REM ---------------------------------------------------------------
where uv >nul 2>&1
if errorlevel 1 (
    echo [1/6] "uv" no encontrado en esta laptop. Instalando automaticamente...
    call :install_uv
    where uv >nul 2>&1
    if errorlevel 1 (
        echo.
        echo [ERROR] No se pudo instalar "uv" automaticamente ^(sin internet
        echo         directo ni via proxy corporativo^). Instalalo a mano:
        echo         https://docs.astral.sh/uv/getting-started/installation/
        echo         y vuelve a correr este .bat.
        pause
        exit /b 1
    )
    echo [1/6] "uv" instalado correctamente.
) else (
    echo [1/6] "uv" ya esta instalado -- todo bien.
)

REM ---------------------------------------------------------------
REM [2/6] Conectividad a la red interna de Walmart (hace falta para
REM       bajar las dependencias Python del paso 4).
REM ---------------------------------------------------------------
echo [2/6] Verificando conectividad a la red de Walmart...
curl -s -o nul --max-time 5 https://pypi.ci.artifacts.walmart.com
if errorlevel 1 (
    echo.
    echo [ERROR] No se alcanza pypi.ci.artifacts.walmart.com.
    echo         Conectate a la VPN de Walmart o a Eagle WiFi e intenta de nuevo.
    pause
    exit /b 1
)
echo [2/6] Conectividad OK.

REM ---------------------------------------------------------------
REM [3/6] Entorno virtual dedicado (propio de esta carpeta).
REM ---------------------------------------------------------------
if not exist ".venv" (
    echo [3/6] Creando entorno virtual dedicado ^(descarga Python solo si hace falta^)...
    uv venv
    if errorlevel 1 (
        echo [ERROR] No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
) else (
    echo [3/6] Entorno virtual ya existe -- se reutiliza.
)

REM ---------------------------------------------------------------
REM [4/6] Dependencias Python (fastapi, duckdb, bigquery, etc).
REM ---------------------------------------------------------------
echo [4/6] Instalando dependencias ^(fastapi, duckdb, bigquery...^)...
uv pip install --python .venv\Scripts\python.exe -r requirements.txt --index-url https://pypi.ci.artifacts.walmart.com/artifactory/api/pypi/external-pypi/simple --allow-insecure-host pypi.ci.artifacts.walmart.com
if errorlevel 1 (
    echo [ERROR] Fallo la instalacion de dependencias. Revisa VPN/Eagle WiFi.
    pause
    exit /b 1
)

REM ---------------------------------------------------------------
REM [5/6] Datos locales (parquet). Esta app se comparte normalmente
REM       CON el .parquet ya incluido -- el usuario final casi nunca
REM       tiene acceso a BigQuery, asi que si falta el archivo Y no
REM       hay gcloud, avisamos claro en vez de tronar con un traceback.
REM ---------------------------------------------------------------
if not exist "historico_diario_combined.parquet" (
    echo [5/6] No hay datos locales todavia.
    where gcloud >nul 2>&1
    if errorlevel 1 (
        echo.
        echo [AVISO] Falta el archivo "historico_diario_combined.parquet"
        echo         en esta carpeta y no tienes "gcloud" ^(acceso a BigQuery^)
        echo         para generarlo tu mismo. Esta mini-app se comparte
        echo         normalmente junto con ese archivo ya incluido --
        echo         pidele al dueno de los datos que te lo mande y
        echo         colocalo en esta misma carpeta, junto al .bat.
        pause
        exit /b 1
    )
    echo         Descargando de BigQuery ^(requiere gcloud autenticado contra
    echo         wmt-intl-cons-mx-users, tiene costo real ~15-17 GB^)...
    .venv\Scripts\python.exe pull_data.py
    if errorlevel 1 (
        echo [ERROR] Fallo la descarga. Revisa tu autenticacion de gcloud/BigQuery.
        pause
        exit /b 1
    )
) else (
    echo [5/6] Datos locales encontrados -- no se vuelven a descargar.
    echo        Para refrescar: borra el .parquet y vuelve a correr este .bat.
)

REM ---------------------------------------------------------------
REM [6/6] Servidor. Si ya hay uno corriendo en 8422 (por ejemplo el
REM       usuario le dio doble-click dos veces), no lo relanzamos --
REM       solo abrimos el navegador (evita el crash de "puerto ocupado"
REM       documentado en el README).
REM ---------------------------------------------------------------
echo [6/6] Verificando si el servidor ya esta corriendo...
curl -s -o nul --max-time 2 http://127.0.0.1:8422
if not errorlevel 1 (
    echo         Ya hay un servidor corriendo en el puerto 8422 -- abriendo el navegador nomas.
    start "" http://127.0.0.1:8422
    goto :eof
)

echo         Levantando servidor -- el navegador se abre solo cuando
echo         el servidor ya este listo para recibir peticiones ^(puede
echo         tardar mas la primera vez si el antivirus escanea python.exe^)...
start "" powershell -NoProfile -WindowStyle Hidden -Command "for ($i=0; $i -lt 60; $i++) { try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8422' -UseBasicParsing -TimeoutSec 1; if ($r.StatusCode -eq 200) { Start-Process 'http://127.0.0.1:8422'; break } } catch {}; Start-Sleep -Seconds 1 }"
echo.
echo Servidor corriendo en esta ventana -- NO la cierres mientras uses la app.
echo Elige tu area en el selector de arriba de la pagina (Todo el Negocio por default).
echo Usa el boton "Tabla de Datos" para precio/costo/margen/CR YoY/MoM/share .com-piso.
echo Para apagarla: Ctrl+C aqui, o simplemente cierra esta ventana.
echo.
.venv\Scripts\python.exe -m uvicorn app:app --port 8422
echo.
echo ============================================================
echo El servidor se detuvo ^(Ctrl+C, cerraste la ventana, o crash^).
echo Si viste un error en rojo arriba, copialo/mandalo como screenshot
echo para poder diagnosticarlo -- esta ventana NO se va a cerrar sola.
echo ============================================================
pause
goto :eof

REM =================================================================
REM Subrutina: instala "uv" probando 3 caminos, en orden de preferencia.
REM No falla el script si uno no funciona -- el caller valida al final
REM con "where uv" si alguno realmente sirvio.
REM =================================================================
:install_uv
where winget >nul 2>&1
if not errorlevel 1 (
    echo         Intentando via winget...
    winget install --id=astral-sh.uv -e --silent --accept-package-agreements --accept-source-agreements >nul 2>&1
    call :refresh_path
    where uv >nul 2>&1
    if not errorlevel 1 exit /b 0
)

echo         Intentando via instalador oficial de astral.sh...
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" >nul 2>&1
call :refresh_path
where uv >nul 2>&1
if not errorlevel 1 exit /b 0

echo         Intentando via proxy corporativo de Walmart...
set "HTTP_PROXY=http://sysproxy.wal-mart.com:8080"
set "HTTPS_PROXY=http://sysproxy.wal-mart.com:8080"
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" >nul 2>&1
set "HTTP_PROXY="
set "HTTPS_PROXY="
call :refresh_path
exit /b 0

REM uv se instala en %USERPROFILE%\.local\bin (o \.cargo\bin en
REM versiones viejas). Lo agregamos al PATH de esta sesion sin
REM necesidad de reiniciar la ventana de cmd.
:refresh_path
set "PATH=%PATH%;%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin"
exit /b 0
