import requests
import logging
import time
from config.settings import DB_AUTH_API_URL

logger = logging.getLogger(__name__)

_session = requests.Session()
_json_headers = {"Content-Type": "application/json"}

def validar_usuario(username: str, password: str):
    url = f"{DB_AUTH_API_URL}/auth/validar"
    try:
        start = time.perf_counter()
        payload = {"usuario": username, "password": password}
        resp = _session.post(url, json=payload, headers=_json_headers, timeout=1)
        resp.raise_for_status()
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("[LATENCY][SOAP->AuthREST][validar_usuario] total_ms=%.2f status=%s", elapsed_ms, resp.status_code)
        return resp.json()
    except Exception as e:
        logger.error(f"Error al validar usuario en {url}: {e}")
        return {"valido": False, "error": str(e)}


def validar_token(token: str):
    url = f"{DB_AUTH_API_URL}/auth/validar_token"
    try:
        start = time.perf_counter()
        payload = {"token": token}
        resp = _session.post(url, json=payload, headers=_json_headers, timeout=1)
        resp.raise_for_status()
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("[LATENCY][SOAP->AuthREST][validar_token] total_ms=%.2f status=%s", elapsed_ms, resp.status_code)
        return resp.json()
    except Exception as e:
        logger.error(f"Error al validar token en {url}: {e}")
        return {"valido": False, "id_usuario": None, "error": str(e)}



def crear_usuario(username: str, email: str, password: str, id_rol: int):
    url = f"{DB_AUTH_API_URL}/auth/crear_usuario"
    try:
        start = time.perf_counter()
        resp = _session.post(url, json={
            "username": username,
            "email": email,
            "password": password,
            "id_rol": id_rol
        }, timeout=1)
        resp.raise_for_status()
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("[LATENCY][SOAP->AuthREST][crear_usuario] total_ms=%.2f status=%s", elapsed_ms, resp.status_code)
        return resp.json()
    except Exception as e:
        logger.error(f"Error al crear usuario en {url}: {e}")
        return {"success": False, "error": str(e)}
    
def logout_usuario():
    url = f"{DB_AUTH_API_URL}/auth/logout"
    try:
        start = time.perf_counter()
        resp = _session.post(url, timeout=1)
        resp.raise_for_status()
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("[LATENCY][SOAP->AuthREST][logout] total_ms=%.2f status=%s", elapsed_ms, resp.status_code)
        return resp.json()
    except Exception as e:
        return {"success": False, "error": str(e)}

