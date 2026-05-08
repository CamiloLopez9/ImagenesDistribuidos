# nodo_manager.py
import Pyro5.api
from Pyro5.api import URI, Proxy
import requests
import random

class Nodo:
    def __init__(self, nombre, ip, estado, proxy):
        self.nombre = nombre
        self.ip = ip
        self.estado = estado
        self.proxy = proxy
        self.id = None

class NodoManager:
    def __init__(self, ns_host="localhost", ns_port=9090, bd_url="http://localhost:5003"):
        self.ns_host = ns_host
        self.ns_port = ns_port
        self.bd_url = bd_url
        self.nodos = []

    def actualizar_nodos(self):
        try:
            ns = Pyro5.api.locate_ns(host=self.ns_host, port=self.ns_port)
            registros = ns.list(prefix="nodo")
            print(f"[DEBUG] Registros Pyro encontrados: {registros}")
            self.nodos = []
    
            for nombre, uri_str in registros.items():
                uri = URI(uri_str)
                proxy = Proxy(uri)
                ip = uri.host
                estado = self._consultar_estado_bd(nombre)
                print(f"[DEBUG] Nodo {nombre} estado en BD: {estado}")
    
                if estado == "activo":
                    nodo = Nodo(nombre, ip, estado, proxy)
                    nodo.id = self._consultar_id_bd(nombre)
                    self.nodos.append(nodo)
    
            print(f"[DEBUG] Nodos activos cargados: {[n.nombre for n in self.nodos]}")
    
        except Exception as e:
            print(f"Error al actualizar nodos: {e}")


    def seleccionar_nodo(self):
        self.actualizar_nodos()
        if not self.nodos:
            return None
        return random.choice(self.nodos)

    def _consultar_estado_bd(self, nombre_nodo):
        try:
            r = requests.get(f"{self.bd_url}/nodos/estado/{nombre_nodo}")
            if r.status_code == 200:
                return r.json().get("estado", "inactivo")
        except:
            pass
        return "inactivo"

    def _consultar_id_bd(self, nombre_nodo):
        try:
            r = requests.get(f"{self.bd_url}/nodos/id/{nombre_nodo}")
            if r.status_code == 200:
                return r.json().get("id_nodo")
        except:
            pass
        return None