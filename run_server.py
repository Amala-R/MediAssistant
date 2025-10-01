import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent / "src"))

from src.api.medical_api import start_server

if __name__ == "__main__":
    print("Starting Medical AI API Server...")
    print("Server will be available at: http://localhost:8080")
    print("API Documentation: http://localhost:8080/docs")
    start_server() 