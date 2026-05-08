# job_queue.py
from collections import deque

class JobQueue:
    def __init__(self):
        self.pendientes = deque()
        self.en_proceso = {}
        self.finalizadas = {}

    def agregar_solicitud(self, id_solicitud, lote):
        self.pendientes.append((id_solicitud, lote))

    def tomar_siguiente(self):
        if self.pendientes:
            id_solicitud, lote = self.pendientes.popleft()
            self.en_proceso[id_solicitud] = lote
            return id_solicitud, lote
        return None, None

    def finalizar_solicitud(self, id_solicitud):
        lote = self.en_proceso.pop(id_solicitud, None)
        if lote:
            self.finalizadas[id_solicitud] = lote

    def estado_solicitud(self, id_solicitud):
        if id_solicitud in self.finalizadas:
            return "finalizada"
        elif id_solicitud in self.en_proceso:
            return "en proceso"
        elif any(id_solicitud == s[0] for s in self.pendientes):
            return "pendiente"
        else:
            return "desconocida"