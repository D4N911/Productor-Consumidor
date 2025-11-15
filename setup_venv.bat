@echo off
REM Script para crear y configurar el entorno virtual en Windows

echo ==========================================
echo Configurando entorno virtual
echo ==========================================

REM Verifica que Python esté instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python no está instalado
    exit /b 1
)

REM Crea el entorno virtual si no existe
if not exist "venv" (
    echo Creando entorno virtual...
    python -m venv venv
    echo [OK] Entorno virtual creado
) else (
    echo [INFO] El entorno virtual ya existe
)

REM Activa el entorno virtual
echo Activando entorno virtual...
call venv\Scripts\activate.bat

REM Actualiza pip
echo Actualizando pip...
python -m pip install --upgrade pip >nul 2>&1

REM Instala las dependencias
echo Instalando dependencias...
pip install -r requirements.txt

REM Genera los archivos proto
echo Generando archivos proto...
python generate_proto.py

echo.
echo ==========================================
echo Configuracion completada
echo ==========================================
echo.
echo Para activar el entorno virtual manualmente, ejecuta:
echo   venv\Scripts\activate.bat
echo.
echo Para desactivar el entorno virtual:
echo   deactivate
echo.

pause

