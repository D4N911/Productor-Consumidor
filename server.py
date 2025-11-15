"""
Servidor gRPC para el sistema productor-consumidor.

Este servidor genera tripletes únicos de números aleatorios (1-1000) y los almacena
en una cola. Los clientes consumen estos números, los procesan y devuelven resultados.
El servidor mantiene estadísticas de qué clientes procesaron más resultados.
El sistema se detiene automáticamente después de 1 millón de resultados.
"""

import grpc
import random
import threading
import time
from concurrent import futures
from collections import defaultdict, deque
from typing import Set, Tuple

import numbers_pb2
import numbers_pb2_grpc


class NumberServiceServicer(numbers_pb2_grpc.NumberServiceServicer):
    """
    Implementación del servicio gRPC para números.
    
    Gestiona:
    - Generación de tripletes únicos de números aleatorios
    - Cola de números pendientes
    - Recepción de resultados de clientes
    - Estadísticas de procesamiento por cliente
    - Detención automática al alcanzar 1 millón de resultados
    """
    
    def __init__(self):
        """Inicializa el servidor con cola, conjunto de tripletes únicos y estadísticas."""
        self.queue = deque()  # Cola de tripletes de números
        self.unique_triplets: Set[Tuple[int, int, int]] = set()  # Conjunto para garantizar unicidad
        self.client_stats = defaultdict(int)  # Estadísticas por cliente: {client_id: count}
        self.total_results = 0  # Contador total de resultados procesados
        self.lock = threading.Lock()  # Lock para sincronización
        self.max_results = 1_000_000  # Límite de resultados
        self.system_complete = False  # Flag para indicar si el sistema completó
        
        # Inicia el generador de números en un hilo separado
        self.generator_thread = threading.Thread(target=self._generate_numbers, daemon=True)
        self.generator_thread.start()
        
        print(f"[Servidor] Iniciado. Objetivo: {self.max_results:,} resultados")
    
    def _generate_numbers(self):
        """
        Genera tripletes únicos de números aleatorios y los agrega a la cola.
        
        Este método se ejecuta en un hilo separado y genera números continuamente
        hasta que el sistema se complete o se alcance un límite razonable de tripletes únicos.
        """
        max_attempts = 1000  # Límite de intentos para evitar bucles infinitos
        attempts = 0
        
        while not self.system_complete and attempts < max_attempts:
            # Genera un triplete de números aleatorios
            triplet = (
                random.randint(1, 1000),
                random.randint(1, 1000),
                random.randint(1, 1000)
            )
            
            # Verifica unicidad
            if triplet not in self.unique_triplets:
                with self.lock:
                    if not self.system_complete:
                        self.unique_triplets.add(triplet)
                        self.queue.append(triplet)
                        attempts = 0  # Reinicia contador si hay éxito
                time.sleep(0.001)  # Pequeña pausa para no saturar
            else:
                attempts += 1
                if attempts >= 100:  # Si hay muchos duplicados, espera un poco más
                    time.sleep(0.01)
        
        if attempts >= max_attempts:
            print(f"[Servidor] Se alcanzó el límite de intentos para generar tripletes únicos")
    
    def GetNumbers(self, request, context):
        """
        Endpoint gRPC para que los clientes obtengan números para procesar.
        
        Args:
            request: GetNumbersRequest con el client_id
            context: Contexto gRPC
            
        Returns:
            GetNumbersResponse con tres números aleatorios o indicando que no hay disponibles
        """
        with self.lock:
            if self.system_complete:
                return numbers_pb2.GetNumbersResponse(available=False)
            
            if len(self.queue) > 0:
                triplet = self.queue.popleft()
                return numbers_pb2.GetNumbersResponse(
                    numbers=list(triplet),
                    available=True
                )
            else:
                return numbers_pb2.GetNumbersResponse(available=False)
    
    def SubmitResult(self, request, context):
        """
        Endpoint gRPC para que los clientes envíen resultados procesados.
        
        Args:
            request: SubmitResultRequest con client_id, result y numbers
            context: Contexto gRPC
            
        Returns:
            SubmitResultResponse con estado de éxito y total de resultados
        """
        with self.lock:
            if self.system_complete:
                return numbers_pb2.SubmitResultResponse(
                    success=False,
                    total_results=self.total_results,
                    system_complete=True
                )
            
            # Actualiza estadísticas
            self.client_stats[request.client_id] += 1
            self.total_results += 1
            
            # Verifica si se alcanzó el límite
            if self.total_results >= self.max_results:
                self.system_complete = True
                print(f"\n[Servidor] ¡Sistema completado! {self.total_results:,} resultados procesados")
                self._print_top_clients()
            
            # Log periódico cada 10000 resultados
            if self.total_results % 10000 == 0:
                print(f"[Servidor] Total de resultados: {self.total_results:,}")
            
            return numbers_pb2.SubmitResultResponse(
                success=True,
                total_results=self.total_results,
                system_complete=self.system_complete
            )
    
    def GetStats(self, request, context):
        """
        Endpoint gRPC para obtener estadísticas del sistema.
        
        Args:
            request: GetStatsRequest
            context: Contexto gRPC
            
        Returns:
            GetStatsResponse con estadísticas completas
        """
        with self.lock:
            # Ordena clientes por número de resultados procesados
            sorted_clients = sorted(
                self.client_stats.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            client_stats_list = [
                numbers_pb2.ClientStats(
                    client_id=client_id,
                    results_processed=count
                )
                for client_id, count in sorted_clients
            ]
            
            return numbers_pb2.GetStatsResponse(
                total_results=self.total_results,
                total_clients=len(self.client_stats),
                client_stats=client_stats_list,
                system_complete=self.system_complete
            )
    
    def _print_top_clients(self):
        """Imprime los top 10 clientes con más resultados procesados."""
        sorted_clients = sorted(
            self.client_stats.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        print("\n[Servidor] Top 10 Clientes:")
        print("-" * 50)
        for i, (client_id, count) in enumerate(sorted_clients, 1):
            percentage = (count / self.total_results) * 100
            print(f"{i:2d}. {client_id:20s} - {count:8,} resultados ({percentage:5.2f}%)")
        print("-" * 50)


def serve():
    """
    Inicia el servidor gRPC en el puerto 50051.
    """
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    numbers_pb2_grpc.add_NumberServiceServicer_to_server(
        NumberServiceServicer(), server
    )
    
    port = '50051'
    server.add_insecure_port(f'[::]:{port}')
    server.start()
    
    print(f"[Servidor] Escuchando en el puerto {port}")
    print("[Servidor] Presiona Ctrl+C para detener\n")
    
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        print("\n[Servidor] Deteniendo...")
        server.stop(0)


if __name__ == '__main__':
    serve()

