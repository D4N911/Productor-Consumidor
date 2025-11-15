#!/bin/bash

# Script para ejecutar múltiples clientes en paralelo

NUM_CLIENTS=${1:-5}  # Número de clientes (default: 5)
SERVER=${2:-localhost:50051}  # Dirección del servidor

echo "Iniciando $NUM_CLIENTS clientes conectados a $SERVER"
echo "Presiona Ctrl+C para detener todos los clientes"
echo ""

# Función para limpiar procesos al salir
cleanup() {
    echo ""
    echo "Deteniendo todos los clientes..."
    kill $(jobs -p) 2>/dev/null
    exit
}

trap cleanup SIGINT SIGTERM

# Inicia múltiples clientes en background
for i in $(seq 1 $NUM_CLIENTS); do
    python3 client.py --client-id "client_$i" --server "$SERVER" &
done

# Espera a que todos los procesos terminen
wait

