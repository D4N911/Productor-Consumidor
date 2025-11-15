#!/bin/bash

# Script para crear y configurar el entorno virtual

echo "=========================================="
echo "Configurando entorno virtual"
echo "=========================================="

# Verifica que Python 3 esté instalado
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 no está instalado"
    exit 1
fi

# Crea el entorno virtual si no existe
if [ ! -d "venv" ]; then
    echo "Creando entorno virtual..."
    python3 -m venv venv
    echo "[OK] Entorno virtual creado"
else
    echo "[INFO] El entorno virtual ya existe"
fi

# Activa el entorno virtual
echo "Activando entorno virtual..."
source venv/bin/activate

# Actualiza pip
echo "Actualizando pip..."
pip install --upgrade pip setuptools wheel > /dev/null 2>&1

# Instala las dependencias
echo "Instalando dependencias..."
# Intenta instalar con wheels precompilados primero
if ! pip install -r requirements.txt 2>/dev/null; then
    echo "[INFO] Instalación estándar falló, intentando con flags alternativos..."
    pip install grpcio grpcio-tools --no-build-isolation
fi

# Genera los archivos proto
echo "Generando archivos proto..."
python3 generate_proto.py

echo ""
echo "=========================================="
echo "Configuración completada"
echo "=========================================="
echo ""
echo "Para activar el entorno virtual manualmente, ejecuta:"
echo "  source venv/bin/activate"
echo ""
echo "Para desactivar el entorno virtual:"
echo "  deactivate"
echo ""

