"""
Cliente gRPC para el sistema productor-consumidor.

Este cliente se conecta al servidor, obtiene tripletes de números aleatorios,
aplica una función matemática (suma) y devuelve el resultado al servidor.
Puede ejecutarse múltiples instancias para simular n clientes.
"""

import grpc
import sys
import time
import uuid

import numbers_pb2
import numbers_pb2_grpc


class NumberClient:
    """
    Cliente que consume números del servidor y procesa resultados.
    
    El cliente:
    1. Se conecta al servidor gRPC
    2. Solicita números para procesar
    3. Aplica función matemática (suma)
    4. Envía resultado al servidor
    5. Repite hasta que el sistema se complete
    """
    
    def __init__(self, client_id=None, server_address='localhost:50051'):
        """
        Inicializa el cliente.
        
        Args:
            client_id: Identificador único del cliente (se genera automáticamente si es None)
            server_address: Dirección del servidor gRPC
        """
        self.client_id = client_id or f"client_{uuid.uuid4().hex[:8]}"
        self.server_address = server_address
        self.channel = None
        self.stub = None
        self.results_processed = 0
        
    def connect(self):
        """Establece conexión con el servidor gRPC."""
        try:
            self.channel = grpc.insecure_channel(self.server_address)
            self.stub = numbers_pb2_grpc.NumberServiceStub(self.channel)
            print(f"[{self.client_id}] Conectado al servidor {self.server_address}")
        except Exception as e:
            print(f"[{self.client_id}] Error al conectar: {e}")
            sys.exit(1)
    
    def disconnect(self):
        """Cierra la conexión con el servidor."""
        if self.channel:
            self.channel.close()
            print(f"[{self.client_id}] Desconectado")
    
    def process_numbers(self, numbers):
        """
        Aplica función matemática a los números recibidos.
        
        En este caso, calcula la suma de los tres números.
        
        Args:
            numbers: Lista de tres números enteros
            
        Returns:
            Resultado de la función matemática (suma)
        """
        return sum(numbers)
    
    def run(self):
        """
        Bucle principal del cliente.
        
        Solicita números, los procesa y envía resultados continuamente
        hasta que el sistema se complete.
        """
        self.connect()
        
        consecutive_empty = 0
        max_empty = 10  # Máximo de respuestas vacías consecutivas antes de esperar
        
        try:
            while True:
                # Solicita números al servidor
                request = numbers_pb2.GetNumbersRequest(client_id=self.client_id)
                response = self.stub.GetNumbers(request)
                
                if not response.available:
                    consecutive_empty += 1
                    if consecutive_empty >= max_empty:
                        time.sleep(0.1)  # Espera si no hay números disponibles
                    continue
                
                consecutive_empty = 0
                
                # Procesa los números
                numbers = list(response.numbers)
                result = self.process_numbers(numbers)
                
                # Envía el resultado al servidor
                submit_request = numbers_pb2.SubmitResultRequest(
                    client_id=self.client_id,
                    result=result,
                    numbers=numbers
                )
                submit_response = self.stub.SubmitResult(submit_request)
                
                self.results_processed += 1
                
                # Log periódico
                if self.results_processed % 1000 == 0:
                    print(f"[{self.client_id}] Procesados: {self.results_processed:,} | "
                          f"Total sistema: {submit_response.total_results:,}")
                
                # Verifica si el sistema se completó
                if submit_response.system_complete:
                    print(f"[{self.client_id}] Sistema completado. "
                          f"Total procesados por este cliente: {self.results_processed:,}")
                    break
                
                # Pequeña pausa para no saturar
                time.sleep(0.001)
                
        except KeyboardInterrupt:
            print(f"\n[{self.client_id}] Interrumpido por el usuario")
        except grpc.RpcError as e:
            print(f"[{self.client_id}] Error gRPC: {e.code()} - {e.details()}")
        finally:
            self.disconnect()
            print(f"[{self.client_id}] Total de resultados procesados: {self.results_processed:,}")


def get_stats(server_address='localhost:50051'):
    """
    Función auxiliar para consultar estadísticas del servidor.
    
    Args:
        server_address: Dirección del servidor gRPC
    """
    try:
        channel = grpc.insecure_channel(server_address)
        stub = numbers_pb2_grpc.NumberServiceStub(channel)
        
        request = numbers_pb2.GetStatsRequest()
        response = stub.GetStats(request)
        
        print("\n" + "=" * 60)
        print("ESTADÍSTICAS DEL SISTEMA")
        print("=" * 60)
        print(f"Total de resultados: {response.total_results:,}")
        print(f"Total de clientes: {response.total_clients}")
        print(f"Sistema completado: {'Sí' if response.system_complete else 'No'}")
        print("\nTop 10 Clientes:")
        print("-" * 60)
        for i, stats in enumerate(response.client_stats[:10], 1):
            percentage = (stats.results_processed / response.total_results * 100) if response.total_results > 0 else 0
            print(f"{i:2d}. {stats.client_id:20s} - {stats.results_processed:8,} resultados ({percentage:5.2f}%)")
        print("=" * 60)
        
        channel.close()
    except Exception as e:
        print(f"Error al obtener estadísticas: {e}")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Cliente gRPC para sistema productor-consumidor')
    parser.add_argument('--client-id', type=str, help='ID único del cliente')
    parser.add_argument('--server', type=str, default='localhost:50051', help='Dirección del servidor')
    parser.add_argument('--stats', action='store_true', help='Mostrar estadísticas y salir')
    
    args = parser.parse_args()
    
    if args.stats:
        get_stats(args.server)
    else:
        client = NumberClient(client_id=args.client_id, server_address=args.server)
        client.run()

