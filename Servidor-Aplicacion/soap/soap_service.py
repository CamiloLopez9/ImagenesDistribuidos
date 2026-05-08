import logging
from spyne import Application, rpc, ServiceBase, Unicode, Integer, Boolean
from spyne.protocol.soap import Soap11
from spyne.server.wsgi import WsgiApplication
from pathlib import Path

from services.auth_client import validar_usuario, crear_usuario, logout_usuario, validar_token as validar_token_auth
from coordinador.coordinador import Coordinador

import re, json, html, xml.etree.ElementTree as ET
import time

# Configuración de logging
LOG_FILE = Path(__file__).resolve().parent.parent.parent / "latency_logs.txt"


def configure_logging() -> None:
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    file_handler_exists = any(
        isinstance(handler, logging.FileHandler)
        and Path(getattr(handler, "baseFilename", "")) == LOG_FILE
        for handler in root_logger.handlers
    )
    if not file_handler_exists:
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        root_logger.addHandler(file_handler)

    if not root_logger.handlers:
        logging.basicConfig(level=logging.INFO)


configure_logging()
logger = logging.getLogger(__name__)

# =========================
# Servicio de Autenticación
# =========================
class AuthService(ServiceBase):

    # Reemplazar el método login actual

    # En soap_service.py, método login
    @rpc(Unicode, Unicode, _returns=Unicode)
    def login(ctx, username, password):
        total_start = time.perf_counter()
        try:
            auth_start = time.perf_counter()
            result = validar_usuario(username, password)
            auth_ms = (time.perf_counter() - auth_start) * 1000
            
            serialize_start = time.perf_counter()
            if result.get("valido"):
                jwt_token = result.get("jwt", "")
                response = {
                    "valido": True,
                    "id_usuario": result.get("id_usuario", 0),
                    "token": jwt_token
                }
            else:
                response = {"valido": False, "id_usuario": 0, "token": ""}

            response_str = json.dumps(response)
            serialize_ms = (time.perf_counter() - serialize_start) * 1000
            total_ms = (time.perf_counter() - total_start) * 1000
            logger.info(
                "[LATENCY][SOAP AuthService.login] auth_rest_ms=%.2f serialize_ms=%.2f total_ms=%.2f valido=%s",
                auth_ms,
                serialize_ms,
                total_ms,
                response.get("valido", False),
            )
            return response_str
            
        except Exception as e:
            total_ms = (time.perf_counter() - total_start) * 1000
            logger.error("[LATENCY][SOAP AuthService.login] failed total_ms=%.2f", total_ms)
            logger.error(f"Error en login: {e}", exc_info=True)
            return json.dumps({"valido": False, "id_usuario": 0, "token": ""})

    @rpc(Unicode, Unicode, Unicode, Integer, _returns=Unicode)
    def register(ctx, username, email, password, id_rol):
        logger.info(f"Intentando registrar usuario={username}, email={email}")
        try:
            import requests

            payload = {
                "username": username,
                "email": email,
                "password": password,
                "id_rol": id_rol
            }

            logger.info(f"Enviando payload: {payload}")

            r = requests.post(
                "http://localhost:5002/auth/crear_usuario",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=5
            )

            logger.info(f"Response status: {r.status_code}")
            logger.info(f"Response body: {r.text}")

            if r.status_code == 200:
                result = r.json()
                logger.info(f"Result: {result}")

                if result.get("success"):
                    msg = f"Usuario creado con ID {result['id_usuario']}"
                    logger.info(msg)
                    return msg
                else:
                    msg = f"Error: {result.get('error', 'desconocido')}"
                    logger.error(msg)
                    return msg
            else:
                msg = f"Error HTTP: {r.status_code} - {r.text}"
                logger.error(msg)
                return msg

        except Exception as e:
            logger.error(f"Error en register: {e}", exc_info=True)
            return f"Error interno: {str(e)}"

    @rpc(_returns=Unicode)
    def logout(ctx):
        logger.info("Intentando cerrar sesión")
        try:
            result = logout_usuario()
            if result.get("success"):
                return "Sesión cerrada correctamente"
            return f"Error: {result.get('error', 'desconocido')}"
        except Exception as e:
            logger.error(f"Error en logout: {e}", exc_info=True)
            return f"Error interno: {str(e)}"

# ==============================
# Validar Token (SOAP)
# ==============================


    @rpc(Unicode, _returns=Unicode)
    def validar_token(ctx, token):
        """
        Valida un token JWT y devuelve id_usuario.
        """
        try:
            logger.info("Validando token JWT en servicio de autenticacion")
            resultado = validar_token_auth(token)
            return json.dumps(resultado)
            
        except Exception as e:
            logger.error(f"Error en validar_token: {e}", exc_info=True)
            return json.dumps({"valido": False, "id_usuario": 0})

# ==============================
# Servicio de Procesamiento de Imágenes
# ==============================
coordinador = Coordinador()

class ProcesadorImagenesService(ServiceBase):

    @rpc(Unicode, Unicode, _returns=Unicode)
    def procesar_lote(ctx, token, lote_json):
        try:
            print("DEBUG token:", token)
            print("DEBUG lote_json recibido:", repr(lote_json))
            
            # Limpiar el string
            lote_json_limpio = lote_json.strip()
            
            # CRÍTICO: Remover comillas simples o dobles externas si existen
            if lote_json_limpio.startswith("'") and lote_json_limpio.endswith("'"):
                lote_json_limpio = lote_json_limpio[1:-1]
            elif lote_json_limpio.startswith('"') and lote_json_limpio.endswith('"'):
                lote_json_limpio = lote_json_limpio[1:-1]
            
            print("DEBUG lote_json limpio:", repr(lote_json_limpio))
            
            if not lote_json_limpio:
                return json.dumps({"error": "lote_json vacío"})
            
            # Parsear JSON
            lote = json.loads(lote_json_limpio)
            
            print("DEBUG JSON parseado correctamente")
    
            # Procesar con el coordinador
            resultado = coordinador.procesar_solicitud(token, lote)
    
            return json.dumps(resultado)
    
        except json.JSONDecodeError as e:
            print(f"ERROR JSON Decode: {e}")
            print(f"Contenido recibido: {repr(lote_json[:500])}")
            return json.dumps({"error": f"JSON inválido: {str(e)}"})
        except Exception as e:
            print(f"ERROR General: {e}")
            import traceback
            traceback.print_exc()
            return json.dumps({"error": str(e)})

    @rpc(Unicode, _returns=Unicode)
    def consultar_resultados(ctx, id_solicitud):
        try:
            resultado = coordinador.db.consultar_resultados(id_solicitud)
            return json.dumps(resultado)
        except Exception as e:
            return json.dumps({"error": str(e)})

# =========================
# Unificación de Servicios
# =========================
soap_app = Application(
    [AuthService, ProcesadorImagenesService],
    tns="multi.soap.service",
    in_protocol=Soap11(validator="lxml"),
    out_protocol=Soap11()
)

wsgi_app = WsgiApplication(soap_app)