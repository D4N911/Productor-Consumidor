"""
Script para generar código Python a partir del archivo .proto
"""

import subprocess
import sys
import os

def generate_proto():
    """Genera los archivos Python a partir del proto."""
    proto_file = "proto/numbers.proto"
    output_dir = "."
    
    if not os.path.exists(proto_file):
        print(f"Error: No se encuentra el archivo {proto_file}")
        sys.exit(1)
    
    try:
        subprocess.run([
            sys.executable, "-m", "grpc_tools.protoc",
            f"--proto_path=proto",
            f"--python_out={output_dir}",
            f"--grpc_python_out={output_dir}",
            proto_file
        ], check=True)
        print(f"[OK] Archivos generados exitosamente desde {proto_file}")
        print("  - numbers_pb2.py")
        print("  - numbers_pb2_grpc.py")
    except subprocess.CalledProcessError as e:
        print(f"Error al generar archivos proto: {e}")
        sys.exit(1)
    except FileNotFoundError:
        print("Error: grpc_tools no está instalado. Ejecuta: pip install grpcio-tools")
        sys.exit(1)

if __name__ == "__main__":
    generate_proto()

