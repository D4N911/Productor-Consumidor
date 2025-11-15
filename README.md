# Sistema Productor-Consumidor con gRPC

Sistema distribuido que implementa un patrón productor-consumidor usando gRPC, donde un servidor genera tripletes únicos de números aleatorios y múltiples clientes los procesan aplicando una función matemática.

## Descripción

El sistema consta de:

- **Servidor (Productor)**: Genera tripletes únicos de números aleatorios (1-1000) y los almacena en una cola
- **Clientes (Consumidores)**: Toman números de la cola, aplican una función matemática (suma) y devuelven resultados
- **Tracking**: El servidor mantiene estadísticas de qué clientes procesaron más resultados
- **Límite**: El sistema se detiene automáticamente después de 1 millón de resultados

## Arquitectura

Ver el archivo `ARQUITECTURA.md` para el diagrama detallado de la arquitectura distribuida.

### Componentes Principales

1. **Servidor gRPC** (`server.py`)
   - Genera tripletes únicos de números aleatorios
   - Mantiene una cola de números pendientes
   - Recibe y procesa resultados de clientes
   - Mantiene estadísticas por cliente
   - Se detiene al alcanzar 1 millón de resultados

2. **Cliente gRPC** (`client.py`)
   - Se conecta al servidor
   - Solicita números para procesar
   - Aplica función matemática (suma)
   - Envía resultados al servidor

3. **Protocolo gRPC** (`proto/numbers.proto`)
   - Define los mensajes y servicios
   - `GetNumbers`: Cliente solicita números
   - `SubmitResult`: Cliente envía resultados
   - `GetStats`: Consulta estadísticas

## Instalación

### Requisitos

- Python 3.7+
- pip

### Opción 1: Usando Entorno Virtual (Recomendado)

El proyecto incluye scripts para crear y configurar automáticamente un entorno virtual:

**En Linux/Mac:**
```bash
./setup_venv.sh
```

**En Windows:**
```cmd
setup_venv.bat
```

Este script:
- Crea un entorno virtual en la carpeta `venv`
- Instala todas las dependencias
- Genera los archivos proto necesarios

**Para activar el entorno virtual manualmente:**

En Linux/Mac:
```bash
source venv/bin/activate
# O usar el script helper:
./activate_venv.sh
```

En Windows:
```cmd
venv\Scripts\activate.bat
```

**Para desactivar el entorno virtual:**
```bash
deactivate
```

### Opción 2: Instalación Manual

1. **Clonar o descargar el proyecto**

2. **Crear entorno virtual (opcional pero recomendado)**:
```bash
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate.bat
```

3. **Instalar dependencias**:
```bash
pip install -r requirements.txt
```

4. **Generar código Python a partir del proto**:
```bash
python3 generate_proto.py
```

Esto generará los archivos:
- `numbers_pb2.py`
- `numbers_pb2_grpc.py`

## Uso

### 1. Iniciar el servidor

En una terminal:
```bash
python3 server.py
```

El servidor iniciará en el puerto `50051` y comenzará a generar números aleatorios.

### 2. Iniciar clientes

En terminales separadas o usando el script:

**Opción A: Cliente individual**
```bash
python3 client.py
```

**Opción B: Cliente con ID personalizado**
```bash
python3 client.py --client-id mi_cliente_1
```

**Opción C: Múltiples clientes (usando script)**
```bash
chmod +x run_multiple_clients.sh
./run_multiple_clients.sh 5  # Ejecuta 5 clientes
```

**Opción D: Múltiples clientes manualmente**
Abre múltiples terminales y ejecuta:
```bash
python3 client.py --client-id client_1
python3 client.py --client-id client_2
python3 client.py --client-id client_3
# ... etc
```

### 3. Consultar estadísticas

En cualquier momento, puedes consultar las estadísticas:
```bash
python3 client.py --stats
```

## Características

### Generación de Números Únicos

- El servidor genera tripletes de números aleatorios en el rango 1-1000
- Utiliza un conjunto (set) para garantizar que cada triplete sea único
- Los tripletes se almacenan en una cola thread-safe

### Procesamiento Distribuido

- Múltiples clientes pueden conectarse simultáneamente
- Cada cliente procesa números de forma independiente
- El servidor maneja múltiples conexiones concurrentes

### Estadísticas

- El servidor mantiene un contador por cliente
- Al completarse, muestra el top 10 de clientes
- Se puede consultar estadísticas en tiempo real

### Detención Automática

- El sistema se detiene automáticamente al alcanzar 1,000,000 de resultados
- Los clientes reciben notificación cuando el sistema se completa
- El servidor muestra estadísticas finales

## Configuración

### Cambiar el límite de resultados

Edita `server.py` y modifica:
```python
self.max_results = 1_000_000  # Cambia este valor
```

### Cambiar el rango de números

Edita `server.py` en el método `_generate_numbers()`:
```python
triplet = (
    random.randint(1, 1000),  # Cambia estos valores
    random.randint(1, 1000),
    random.randint(1, 1000)
)
```

### Cambiar la función matemática

Edita `client.py` en el método `process_numbers()`:
```python
def process_numbers(self, numbers):
    # Ejemplo: producto en lugar de suma
    result = 1
    for n in numbers:
        result *= n
    return result
```

## Estructura del Proyecto

```
Productor-Consumidor/
├── proto/
│   └── numbers.proto          # Definición del protocolo gRPC
├── server.py                  # Servidor gRPC (Productor)
├── client.py                  # Cliente gRPC (Consumidor)
├── generate_proto.py          # Script para generar código Python
├── run_multiple_clients.sh    # Script para ejecutar múltiples clientes
├── requirements.txt           # Dependencias Python
├── README.md                  # Este archivo
└── ARQUITECTURA.md            # Diagrama de arquitectura
```

## Pruebas

### Prueba básica

1. Inicia el servidor: `python3 server.py`
2. En otra terminal, inicia un cliente: `python3 client.py`
3. Observa cómo se procesan los números

### Prueba con múltiples clientes

1. Inicia el servidor: `python3 server.py`
2. Ejecuta el script: `./run_multiple_clients.sh 10`
3. Observa cómo múltiples clientes procesan números en paralelo

### Verificar estadísticas

Mientras el sistema está corriendo:
```bash
python3 client.py --stats
```

## Notas

- El servidor genera números en un hilo separado para no bloquear las peticiones
- La cola es thread-safe usando locks de Python
- Los clientes manejan automáticamente la ausencia temporal de números
- El sistema es escalable: puedes agregar tantos clientes como necesites

## Solución de Problemas

### Error: "No module named 'numbers_pb2'"

Ejecuta: `python3 generate_proto.py`

### Error: "Address already in use"

El puerto 50051 está en uso. Cambia el puerto en `server.py` o cierra el proceso que lo está usando.

### Los clientes no reciben números

Verifica que el servidor esté corriendo y que haya generado números. El servidor muestra logs cuando genera números.

## Licencia

Este proyecto es de código abierto y está disponible para uso educativo.

