# services/soap_client.py
from zeep import Client, Settings
from zeep.transports import Transport
from config.settings import SOAP_APP_URL
import logging
import json
import time
import requests
from requests.adapters import HTTPAdapter

logger = logging.getLogger(__name__)

# Pool + keep-alive para reducir costo por apertura de conexiones HTTP SOAP.
_session = requests.Session()
_adapter = HTTPAdapter(pool_connections=30, pool_maxsize=30, max_retries=0, pool_block=False)
_session.mount("http://", _adapter)
_session.mount("https://", _adapter)

_settings = Settings(strict=False, xml_huge_tree=True)


def _build_client(read_timeout: float) -> Client:
    transport = Transport(session=_session, operation_timeout=(0.4, read_timeout))
    return Client(SOAP_APP_URL, transport=transport, settings=_settings)


# Login sigue en la ruta critica, asi que mantiene un timeout corto.
login_client = _build_client(2.2)
# Registro puede tardar mas por bcrypt.hash y commit en DB.
register_client = _build_client(8.0)
logout_client = _build_client(3.0)

def login_user_with_details(username: str, password: str):
    """
    Llama al método SOAP login y parsea la respuesta JSON.
    """
    try:
        total_start = time.perf_counter()
        soap_start = time.perf_counter()
        # La respuesta es un STRING JSON, no un objeto SOAP
        response_str = login_client.service.login(username, password)
        soap_ms = (time.perf_counter() - soap_start) * 1000
        
        # Parsear el JSON
        parse_start = time.perf_counter()
        response_data = json.loads(response_str)
        parse_ms = (time.perf_counter() - parse_start) * 1000
        
        valido = response_data.get("valido", False)
        id_usuario = response_data.get("id_usuario")
        # Compatibilidad: algunos servicios pueden responder jwt o token.
        token = response_data.get("token") or response_data.get("jwt") or ""

        total_ms = (time.perf_counter() - total_start) * 1000
        logger.info(
            "[LATENCY][Gateway->SOAP][login] soap_ms=%.2f parse_ms=%.2f total_ms=%.2f valido=%s",
            soap_ms,
            parse_ms,
            total_ms,
            bool(valido),
        )
        return bool(valido), int(id_usuario) if id_usuario else None, str(token)

    except Exception as e:
        logger.error(f"Error en login SOAP: {e}", exc_info=True)
        return False, None, None

def login_user(username: str, password: str) -> bool:
    """
    Versión simple para compatibilidad (solo devuelve válido/inválido)
    """
    valido, _, _ = login_user_with_details(username, password)
    return valido

def register_user(username: str, email: str, password: str, id_rol: int) -> str:
    """
    Llama al método SOAP register
    """
    try:
        logger.info(f"Llamando a SOAP register para usuario: {username}")
        response = register_client.service.register(username, email, password, id_rol)
        return str(response)
    except Exception as e:
        logger.error(f"Error en register SOAP: {e}", exc_info=True)
        return f"Error interno: {str(e)}"

def logout_user() -> str:
    """
    Llama al método SOAP logout
    """
    try:
        logger.info("Llamando a SOAP logout")
        response = logout_client.service.logout()
        return str(response)
    except Exception as e:
        logger.error(f"Error en logout SOAP: {e}", exc_info=True)
        return f"Error interno: {str(e)}"