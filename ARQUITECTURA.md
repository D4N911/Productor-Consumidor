# Diagrama de Arquitectura Distribuida

## Sistema Productor-Consumidor con gRPC

```
┌─────────────────────────────────────────────────────────────────┐
│                         SERVIDOR gRPC                            │
│                      (Productor/Coordinador)                      │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │          Generador de Números Aleatorios                 │   │
│  │  - Genera tripletes únicos (1-1000)                      │   │
│  │  - Verifica unicidad con Set                             │   │
│  │  - Thread separado para generación continua              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                           │                                       │
│                           ▼                                       │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              Cola de Números (Queue)                     │   │
│  │  - Almacena tripletes pendientes                         │   │
│  │  - Thread-safe con locks                                 │   │
│  │  - FIFO (First In, First Out)                           │   │
│  └──────────────────────────────────────────────────────────┘   │
│                           │                                       │
│                           ▼                                       │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │          Servicio gRPC (NumberService)                  │   │
│  │  - GetNumbers: Distribuye números a clientes            │   │
│  │  - SubmitResult: Recibe resultados de clientes         │   │
│  │  - GetStats: Proporciona estadísticas                   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                           │                                       │
│                           ▼                                       │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │        Sistema de Estadísticas                          │   │
│  │  - Contador por cliente                                  │   │
│  │  - Contador total de resultados                          │   │
│  │  - Detección de límite (1M resultados)                   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  Puerto: 50051                                                    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ gRPC (HTTP/2)
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   Cliente 1  │      │   Cliente 2  │      │  Cliente N   │
│ (Consumidor) │      │ (Consumidor) │      │ (Consumidor) │
│              │      │              │      │              │
│ 1. Solicita  │      │ 1. Solicita  │      │ 1. Solicita  │
│    números   │      │    números   │      │    números   │
│              │      │              │      │              │
│ 2. Recibe    │      │ 2. Recibe    │      │ 2. Recibe    │
│    triplete  │      │    triplete  │      │    triplete  │
│              │      │              │      │              │
│ 3. Calcula   │      │ 3. Calcula   │      │ 3. Calcula   │
│    suma      │      │    suma      │      │    suma      │
│              │      │              │      │              │
│ 4. Envía     │      │ 4. Envía     │      │ 4. Envía     │
│    resultado │      │    resultado │      │    resultado │
└──────────────┘      └──────────────┘      └──────────────┘
```

## Flujo de Datos

### 1. Generación de Números (Productor)

```
Generador → Verificación de Unicidad → Cola
```

- El generador crea tripletes aleatorios
- Verifica que no existan en el conjunto de tripletes únicos
- Si es único, lo agrega a la cola

### 2. Distribución a Clientes

```
Cliente → GetNumbers Request → Servidor
Servidor → GetNumbers Response (triplete) → Cliente
```

- Cliente solicita números disponibles
- Servidor extrae un triplete de la cola
- Servidor envía el triplete al cliente

### 3. Procesamiento

```
Cliente recibe [a, b, c] → Calcula suma → Resultado = a + b + c
```

### 4. Envío de Resultados

```
Cliente → SubmitResult Request → Servidor
Servidor → Actualiza estadísticas → SubmitResult Response
```

- Cliente envía resultado y números procesados
- Servidor actualiza contadores
- Servidor verifica si se alcanzó 1M de resultados

## Componentes y Responsabilidades

### Servidor

| Componente | Responsabilidad |
|------------|----------------|
| Generador de Números | Crea tripletes únicos de números aleatorios |
| Cola | Almacena números pendientes de procesar |
| Servicio gRPC | Expone endpoints para comunicación con clientes |
| Estadísticas | Mantiene contadores y rankings de clientes |
| Controlador | Gestiona detención al alcanzar límite |

### Cliente

| Componente | Responsabilidad |
|------------|----------------|
| Conexión gRPC | Establece comunicación con servidor |
| Solicitante | Pide números para procesar |
| Procesador | Aplica función matemática (suma) |
| Enviador | Devuelve resultados al servidor |

## Características de Diseño

### Concurrencia

- **Servidor**: Thread pool para manejar múltiples clientes simultáneamente
- **Generador**: Thread separado para no bloquear peticiones
- **Cola**: Thread-safe usando locks de Python

### Escalabilidad

- **Horizontal**: Se pueden agregar tantos clientes como se necesite
- **Vertical**: El servidor puede aumentar su thread pool
- **Distribuido**: Los clientes pueden ejecutarse en diferentes máquinas

### Tolerancia a Fallos

- Los clientes manejan errores de conexión
- El servidor continúa funcionando aunque un cliente falle
- Los números no procesados permanecen en la cola

### Unicidad

- Uso de `Set` para garantizar tripletes únicos
- Verificación antes de agregar a la cola
- Evita procesamiento duplicado

## Protocolo gRPC

### Mensajes

```
GetNumbersRequest
  - client_id: string

GetNumbersResponse
  - numbers: int32[] (3 números)
  - available: bool

SubmitResultRequest
  - client_id: string
  - result: int32
  - numbers: int32[]

SubmitResultResponse
  - success: bool
  - total_results: int64
  - system_complete: bool

GetStatsResponse
  - total_results: int64
  - total_clients: int64
  - client_stats: ClientStats[]
  - system_complete: bool
```

### Servicios

```
service NumberService {
  rpc GetNumbers(GetNumbersRequest) returns (GetNumbersResponse);
  rpc SubmitResult(SubmitResultRequest) returns (SubmitResultResponse);
  rpc GetStats(GetStatsRequest) returns (GetStatsResponse);
}
```

## Ejemplo de Ejecución

```
Tiempo 0s:  Servidor inicia, comienza a generar números
Tiempo 1s:  Cliente 1 se conecta, solicita números
Tiempo 1s:  Cliente 2 se conecta, solicita números
Tiempo 2s:  Cliente 1 procesa [123, 456, 789] → 1368
Tiempo 2s:  Cliente 2 procesa [234, 567, 890] → 1827
...
Tiempo X:   Sistema alcanza 1,000,000 resultados
Tiempo X:   Servidor notifica a todos los clientes
Tiempo X:   Sistema se detiene, muestra estadísticas
```

## Consideraciones de Rendimiento

- **Generación**: El generador puede crear números más rápido de lo que se consumen
- **Cola**: Actúa como buffer entre productor y consumidores
- **Red**: gRPC usa HTTP/2 para comunicación eficiente
- **Paralelismo**: Múltiples clientes procesan simultáneamente

## Extensibilidad

El sistema puede extenderse para:

- Diferentes funciones matemáticas (producto, promedio, etc.)
- Priorización de clientes
- Persistencia de resultados
- Monitoreo en tiempo real
- Balanceo de carga entre múltiples servidores

