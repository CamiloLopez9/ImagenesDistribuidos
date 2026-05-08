from fastapi import APIRouter, Depends, Request, Response, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from models import UsuarioAuth
from config.database import SessionLocal
from config.settings import JWT_SECRET, JWT_ALGORITHM, JWT_EXPIRE_MINUTES
from passlib.hash import bcrypt
from datetime import datetime, timedelta
from jose import jwt, JWTError, ExpiredSignatureError
from sqlalchemy import or_
import xml.etree.ElementTree as ET
import json
import logging
import time

router = APIRouter(prefix="/auth")
logger = logging.getLogger(__name__)

# ====== HELPERS JWT ======
def crear_jwt(id_usuario: int, username: str) -> str:
    payload = {
        "sub": str(id_usuario),
        "username": username,
        "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decodificar_jwt(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        sub = payload.get("sub")
        if sub is None:
            return None
        return int(sub)
    except (JWTError, ExpiredSignatureError, ValueError):
        return None

# ====== MODELOS DE ENTRADA ======
class LoginIn(BaseModel):
    usuario: str | None = None    # username o email
    password: str | None = None

class CrearUsuarioIn(BaseModel):
    username: str
    email: str
    password: str
    id_rol: int

# ====== DEPENDENCIA DB ======
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ====== VALIDACIÓN ======
@router.post("/validar")
async def validar(request: Request, db: Session = Depends(get_db)):
    total_start = time.perf_counter()
    body = await request.body()
    content_type = request.headers.get("content-type", "")

    # === JSON ===
    if "application/json" in content_type:
        try:
            parse_start = time.perf_counter()
            data = json.loads(body)
            usuario_input = data.get("usuario")
            password = data.get("password")
            parse_ms = (time.perf_counter() - parse_start) * 1000

            if not usuario_input or not password:
                raise HTTPException(status_code=400, detail="Usuario y contraseña requeridos")

            query_start = time.perf_counter()
            usuario = db.query(UsuarioAuth).filter(
                (UsuarioAuth.username == usuario_input) | (UsuarioAuth.email == usuario_input)
            ).first()
            query_ms = (time.perf_counter() - query_start) * 1000

            verify_start = time.perf_counter()
            valido = (
                usuario is not None
                and usuario.estado == "activo"
                and bcrypt.verify(password, usuario.password_hash)
            )
            verify_ms = (time.perf_counter() - verify_start) * 1000

            if not valido:
                total_ms = (time.perf_counter() - total_start) * 1000
                logger.info(
                    "[LATENCY][AuthAPI /auth/validar JSON] parse_ms=%.2f query_ms=%.2f verify_ms=%.2f jwt_ms=0.00 total_ms=%.2f valido=False",
                    parse_ms,
                    query_ms,
                    verify_ms,
                    total_ms,
                )
                return {"valido": False, "id_usuario": None, "jwt": None}

            jwt_start = time.perf_counter()
            token_jwt = crear_jwt(usuario.id_usuario, usuario.username)
            jwt_ms = (time.perf_counter() - jwt_start) * 1000
            total_ms = (time.perf_counter() - total_start) * 1000
            logger.info(
                "[LATENCY][AuthAPI /auth/validar JSON] parse_ms=%.2f query_ms=%.2f verify_ms=%.2f jwt_ms=%.2f total_ms=%.2f valido=True",
                parse_ms,
                query_ms,
                verify_ms,
                jwt_ms,
                total_ms,
            )
            return {
                "valido": True,
                "id_usuario": usuario.id_usuario,
                "jwt": token_jwt
            }

        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="JSON inválido")

    # === XML / SOAP ===
    else:
        try:
            parse_start = time.perf_counter()
            root = ET.fromstring(body.decode("utf-8"))
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }
            usuario_input = root.find(".//tns:usuario", ns).text
            password = root.find(".//tns:password", ns).text
            parse_ms = (time.perf_counter() - parse_start) * 1000
        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        query_start = time.perf_counter()
        usuario = db.query(UsuarioAuth).filter(
            (UsuarioAuth.username == usuario_input) | (UsuarioAuth.email == usuario_input)
        ).first()
        query_ms = (time.perf_counter() - query_start) * 1000

        verify_start = time.perf_counter()
        valido = (
            usuario is not None
            and usuario.estado == "activo"
            and bcrypt.verify(password, usuario.password_hash)
        )
        verify_ms = (time.perf_counter() - verify_start) * 1000
        id_usuario = usuario.id_usuario if valido else ""
        jwt_start = time.perf_counter()
        token_jwt = crear_jwt(usuario.id_usuario, usuario.username) if valido else ""
        jwt_ms = (time.perf_counter() - jwt_start) * 1000
        total_ms = (time.perf_counter() - total_start) * 1000
        logger.info(
            "[LATENCY][AuthAPI /auth/validar SOAP] parse_ms=%.2f query_ms=%.2f verify_ms=%.2f jwt_ms=%.2f total_ms=%.2f valido=%s",
            parse_ms,
            query_ms,
            verify_ms,
            jwt_ms,
            total_ms,
            valido,
        )

        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                          xmlns:tns="multi.soap.service">
            <soapenv:Header/>
            <soapenv:Body>
                <tns:validarResponse>
                    <tns:valido>{"true" if valido else "false"}</tns:valido>
                    <tns:id_usuario>{id_usuario}</tns:id_usuario>
                    <tns:jwt>{token_jwt}</tns:jwt>
                </tns:validarResponse>
            </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")
    
    # Agregar este endpoint al router de usuarios
@router.post("/validar_token")
async def validar_solo_token(request: Request, db: Session = Depends(get_db)):
    """Valida un JWT y devuelve estado + id_usuario."""
    body = await request.body()
    content_type = request.headers.get("content-type", "")

    # === JSON ===
    if "application/json" in content_type:
        try:
            data = json.loads(body)
            token = data.get("token")

            if not token:
                raise HTTPException(status_code=400, detail="Token requerido")

            id_usuario_jwt = decodificar_jwt(token)
            if id_usuario_jwt is not None:
                usuario = db.query(UsuarioAuth).filter(UsuarioAuth.id_usuario == id_usuario_jwt).first()
            else:
                # Fallback para compatibilidad temporal con clientes antiguos
                usuario = db.query(UsuarioAuth).filter(
                    (UsuarioAuth.username == token) | (UsuarioAuth.email == token)
                ).first()

            valido = usuario is not None and usuario.estado == "activo"
            id_usuario = usuario.id_usuario if valido else None

            return {
                "valido": valido,
                "id_usuario": id_usuario
            }

        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="JSON inválido")

    # === XML / SOAP ===
    else:
        try:
            root = ET.fromstring(body.decode("utf-8"))
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }
            token = root.find(".//tns:token", ns).text
        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        id_usuario_jwt = decodificar_jwt(token)
        if id_usuario_jwt is not None:
            usuario = db.query(UsuarioAuth).filter(UsuarioAuth.id_usuario == id_usuario_jwt).first()
        else:
            usuario = db.query(UsuarioAuth).filter(
                (UsuarioAuth.username == token) | (UsuarioAuth.email == token)
            ).first()

        valido = usuario is not None and usuario.estado == "activo"
        id_usuario = usuario.id_usuario if valido else ""

        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                          xmlns:tns="multi.soap.service">
            <soapenv:Header/>
            <soapenv:Body>
                <tns:validar_tokenResponse>
                    <tns:valido>{"true" if valido else "false"}</tns:valido>
                    <tns:id_usuario>{id_usuario}</tns:id_usuario>
                </tns:validar_tokenResponse>
            </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")
    
# ====== OBTIENE ID ======
@router.post("/obtener_id")
async def obtener_id(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")

    # Si es JSON
    if "application/json" in content_type:
        try:
            data = json.loads(body)
            token = data.get("token")
            
            if not token:
                raise HTTPException(status_code=400, detail="Token requerido")
            
            id_usuario_jwt = decodificar_jwt(token)
            if id_usuario_jwt is not None:
                usuario = db.query(UsuarioAuth).filter(UsuarioAuth.id_usuario == id_usuario_jwt).first()
            else:
                usuario = db.query(UsuarioAuth).filter(UsuarioAuth.username == token).first()
            id_usuario = usuario.id_usuario if usuario else None

            return {
                "id_usuario": id_usuario
            }
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="JSON inválido")

    # Si es XML/SOAP
    else:
        try:
            root = ET.fromstring(body.decode("utf-8"))
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }
            token = root.find(".//tns:token", ns).text
        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        id_usuario_jwt = decodificar_jwt(token)
        if id_usuario_jwt is not None:
            usuario = db.query(UsuarioAuth).filter(UsuarioAuth.id_usuario == id_usuario_jwt).first()
        else:
            usuario = db.query(UsuarioAuth).filter(UsuarioAuth.username == token).first()
        id_usuario = usuario.id_usuario if usuario else ""

        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                        xmlns:tns="multi.soap.service">
            <soapenv:Header/>
            <soapenv:Body>
                <tns:obtener_idResponse>
                    <tns:id_usuario>{id_usuario}</tns:id_usuario>
                </tns:obtener_idResponse>
            </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")

# ====== REGISTRO ======
@router.post("/crear_usuario")
async def crear_usuario(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")

    # Si es JSON
    if "application/json" in content_type:
        try:
            data = json.loads(body)
            username = data.get("username")
            email = data.get("email")
            password = data.get("password")
            id_rol = data.get("id_rol")

            if not all([username, email, password, id_rol]):
                raise HTTPException(status_code=400, detail="Faltan campos obligatorios")

            # Usar passlib correctamente
            password_hash = bcrypt.hash(password)

            nuevo_usuario = UsuarioAuth(
                username=username,
                email=email,
                password_hash=password_hash,
                salt=None,  # No necesario con passlib
                id_rol=id_rol
            )
            db.add(nuevo_usuario)
            db.commit()
            db.refresh(nuevo_usuario)
            
            return {
                "success": True,
                "id_usuario": nuevo_usuario.id_usuario
            }
        except Exception as e:
            db.rollback()
            return {
                "success": False,
                "error": str(e)
            }

    # Si es XML/SOAP
    else:
        try:
            root = ET.fromstring(body.decode("utf-8"))
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }
            username = root.find(".//tns:username", ns).text
            email = root.find(".//tns:email", ns).text
            password = root.find(".//tns:password", ns).text
            id_rol = int(root.find(".//tns:id_rol", ns).text)
        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        try:
            # Usar passlib correctamente
            password_hash = bcrypt.hash(password)

            nuevo_usuario = UsuarioAuth(
                username=username,
                email=email,
                password_hash=password_hash,
                salt=None,  # No necesario con passlib
                id_rol=id_rol
            )
            db.add(nuevo_usuario)
            db.commit()
            db.refresh(nuevo_usuario)

            soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
            <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                            xmlns:tns="multi.soap.service">
                <soapenv:Header/>
                <soapenv:Body>
                    <tns:crear_usuarioResponse>
                        <tns:success>true</tns:success>
                        <tns:id_usuario>{nuevo_usuario.id_usuario}</tns:id_usuario>
                    </tns:crear_usuarioResponse>
                </soapenv:Body>
            </soapenv:Envelope>"""

            return Response(content=soap_response, media_type="application/xml")
        except Exception as e:
            db.rollback()
            soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
            <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                            xmlns:tns="multi.soap.service">
                <soapenv:Header/>
                <soapenv:Body>
                    <tns:crear_usuarioResponse>
                        <tns:success>false</tns:success>
                        <tns:error>{str(e)}</tns:error>
                    </tns:crear_usuarioResponse>
                </soapenv:Body>
            </soapenv:Envelope>"""
            return Response(content=soap_response, media_type="application/xml")
# ====== LOGOUT ======
@router.post("/logout")
async def logout(request: Request):
    content_type = request.headers.get("content-type", "")

    # Si es JSON
    if "application/json" in content_type:
        return {
            "success": True,
            "message": "Sesión cerrada correctamente"
        }

    # Si es XML/SOAP
    else:
        soap_response = """<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                        xmlns:tns="multi.soap.service">
            <soapenv:Header/>
            <soapenv:Body>
                <tns:logoutResponse>
                    <tns:success>true</tns:success>
                    <tns:message>Sesión cerrada correctamente</tns:message>
                </tns:logoutResponse>
            </soapenv:Body>
        </soapenv:Envelope>"""
        return Response(content=soap_response, media_type="application/xml")