# db_interface.py
import requests
import json
from datetime import datetime

class DBInterface:
    def __init__(self, base_url="http://localhost:5003"):
        self.base_url = base_url
        print(f"DB Interface: Conectando a REST API en {base_url}")

    def crear_solicitud(self, id_usuario):
        try:
            r = requests.post(f"{self.base_url}/solicitudes/", json={"id_usuario": id_usuario}, timeout=5)
            
            print(f"DB: crear_solicitud - Status: {r.status_code}")
            print(f"DB: crear_solicitud - Response: {r.text[:200]}")
            
            if r.status_code != 200:
                raise Exception(f"Error en BD: Status {r.status_code} - {r.text}")
            
            data = r.json()
            return data.get("id_solicitud")
            
        except requests.exceptions.ConnectionError:
            raise Exception(f"No se puede conectar al servicio de BD en {self.base_url}")
        except json.JSONDecodeError as e:
            raise Exception(f"Error parseando JSON de BD. Respuesta: {r.text}")

    def registrar_imagen(self, id_solicitud, nombre_archivo, ruta_original):
        try:
            payload = {
                "id_solicitud": id_solicitud,
                "nombre_archivo": nombre_archivo,
                "ruta_original": ruta_original,
                "fecha_recepcion": datetime.now().isoformat()
            }
            r = requests.post(f"{self.base_url}/imagenes/", json=payload, timeout=5)
            
            print(f"DB: registrar_imagen - Status: {r.status_code}")
            
            if r.status_code != 200:
                raise Exception(f"Error registrando imagen: {r.status_code} - {r.text}")
            
            data = r.json()
            return data.get("id_imagen")
            
        except requests.exceptions.ConnectionError:
            raise Exception(f"No se puede conectar al servicio de BD")

    def registrar_transformacion(self, id_imagen, nombre, parametros=None):
        try:
            # Convertir parametros a string JSON si es dict
            if isinstance(parametros, dict):
                parametros = json.dumps(parametros)
            
            payload = {
                "id_imagen": id_imagen,
                "nombre": nombre,
                "parametros": parametros or "{}"
            }
            r = requests.post(f"{self.base_url}/transformaciones/", json=payload, timeout=5)
            
            if r.status_code != 200:
                print(f"ADVERTENCIA: Error registrando transformación: {r.status_code} - {r.text}")
                
        except requests.exceptions.ConnectionError:
            print(f"ADVERTENCIA: No se puede conectar al servicio de BD")
        except Exception as e:
            print(f"ADVERTENCIA registrar_transformacion: {e}")

    def registrar_resultado(self, id_imagen, id_nodo, ruta_resultado, formato):
        try:
            payload = {
                "id_imagen": id_imagen,
                "id_nodo": id_nodo,
                "ruta_resultado": ruta_resultado,
                "formato": formato
            }
    
            url = f"{self.base_url}/resultados/"
            r = requests.post(url, json=payload, timeout=5)
    
            print(f"DB: registrar_resultado - URL: {url}")
            print(f"DB: registrar_resultado - Status: {r.status_code}")
            print(f"DB: registrar_resultado - Response: {r.text[:200]}")
    
            if r.status_code != 200:
                raise Exception(f"Error registrando resultado: {r.status_code} - {r.text}")
    
            data = r.json()
            return data.get("id_resultado")
    
        except requests.exceptions.ConnectionError:
            print(f"❌ No se puede conectar al servicio de BD ({self.base_url})")
        except Exception as e:
            print(f"⚠️ Error registrando resultado: {e}")


    def actualizar_estado_solicitud(self, id_solicitud, estado):
        try:
            r = requests.put(f"{self.base_url}/solicitudes/{id_solicitud}/estado", json={"estado": estado}, timeout=5)
            
            if r.status_code != 200:
                print(f"ADVERTENCIA: Error actualizando estado: {r.status_code}")
                
        except requests.exceptions.ConnectionError:
            print(f"ADVERTENCIA: No se puede conectar al servicio de BD")

    def registrar_log(self, id_solicitud, id_nodo, mensaje):
        try:
            payload = {
                "id_solicitud": id_solicitud,
                "id_nodo": id_nodo or 0,
                "mensaje": mensaje,
                "fecha": datetime.now().isoformat()
            }
            r = requests.post(f"{self.base_url}/logs/", json=payload, timeout=5)
            
            if r.status_code != 200:
                print(f"ADVERTENCIA: Error registrando log: {r.status_code}")
                
        except requests.exceptions.ConnectionError:
            print(f"ADVERTENCIA: No se puede conectar al servicio de BD")

    def consultar_resultados(self, id_solicitud):
        try:
            r = requests.get(f"{self.base_url}/solicitudes/{id_solicitud}/resultados", timeout=5)
            
            if r.status_code != 200:
                return {"error": f"Error consultando resultados: {r.status_code}"}
            
            return r.json()
            
        except requests.exceptions.ConnectionError:
            return {"error": "No se puede conectar al servicio de BD"}