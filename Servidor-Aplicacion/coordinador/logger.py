# logger.py
import requests
from datetime import datetime

class Logger:
    def __init__(self, base_url="http://localhost:5003"):
        self.base_url = base_url

    def log(self, id_solicitud, id_nodo, mensaje):
        payload = {
            "id_solicitud": id_solicitud,
            "id_nodo": id_nodo or 0,
            "mensaje": mensaje,
            "fecha": datetime.now().isoformat()
        }
        try:
            requests.post(f"{self.base_url}/logs/", json=payload)
        except Exception as e:
            print(f"Error al registrar log: {e}")