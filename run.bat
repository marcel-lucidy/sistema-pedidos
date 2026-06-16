@echo off
REM Instala dependencias y levanta el Sistema de Gestion de Pedidos (Windows).
REM Uso: doble clic en run.bat, o ejecutarlo desde la terminal.
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
  echo No se encontro Python. Instalalo desde https://www.python.org/downloads/
  echo Importante: marca "Add Python to PATH" durante la instalacion.
  pause
  exit /b 1
)

if not exist ".venv" (
  echo Creando entorno virtual ^(.venv^)...
  python -m venv .venv
)

echo Instalando dependencias...
.venv\Scripts\python.exe -m pip install --quiet --upgrade pip
.venv\Scripts\python.exe -m pip install --quiet -r requirements.txt

echo.
echo Listo. Abriendo http://127.0.0.1:5000
echo Para detener el servidor: Ctrl+C
echo.

start "" http://127.0.0.1:5000
.venv\Scripts\python.exe app.py
