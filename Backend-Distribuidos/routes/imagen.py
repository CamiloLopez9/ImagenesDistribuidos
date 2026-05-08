# backend/routes/imagen.py
from fastapi import APIRouter, File, UploadFile, Header, HTTPException
import requests
import xml.etree.ElementTree as ET
import uuid
from pathlib import Path
import json
import logging
from config.settings import SOAP_APP_URL

router = APIRouter()
logger = logging.getLogger(__name__)

DB_IMAGENES_URL = "http://localhost:5003"

@router.post("/imagenes/subir")
async def subir_imagen(
    file: UploadFile = File(...),
    authorization: str = Header(...)
):
    try:
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Token no válido")
        token = authorization[7:]
        logger.info(f"Subiendo imagen con token: {token}")

        # Llamar al SOAP
        soap_url = SOAP_APP_URL.replace("?wsdl", "")
        xml_body = f"""
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                        xmlns:tns="multi.soap.service">
            <soapenv:Header/>
            <soapenv:Body>
                <tns:validar_token>
                    <tns:token>{token}</tns:token>
                </tns:validar_token>
            </soapenv:Body>
        </soapenv:Envelope>
        """
        headers = {"Content-Type": "text/xml;charset=UTF-8"}

        logger.info("Llamando al SOAP...")
        r = requests.post(soap_url, data=xml_body, headers=headers, timeout=5)
        logger.info(f"Status: {r.status_code}")
        logger.info(f"Response: {r.text}")

        if r.status_code != 200:
            raise HTTPException(status_code=401, detail="Token inválido")

        # Parsear XML SOAP
        root = ET.fromstring(r.text)
        ns = {
            'soap': 'http://schemas.xmlsoap.org/soap/envelope/',
            'tns': 'multi.soap.service'
        }

        # Extraer resultado
        result_elem = root.find('.//tns:validar_tokenResult', ns)
        if result_elem is None:
            # Intentar con otro nombre común
            result_elem = root.find('.//tns:validar_tokenResponse/tns:validar_tokenResult', ns)

        if result_elem is None or result_elem.text is None:
            logger.error("No se encontró validar_tokenResult")
            raise HTTPException(status_code=500, detail="Respuesta SOAP inválida")

        # Parsear JSON
        try:
            result_json = json.loads(result_elem.text)
            valido = result_json.get("valido", False)
            id_usuario = result_json.get("id_usuario")
            
            logger.info(f"Valido: {valido}, ID Usuario: {id_usuario}")
            
            if not valido:
                raise HTTPException(status_code=401, detail="Token inválido")
                
            if id_usuario is None:
                raise HTTPException(status_code=401, detail="Usuario no identificado")
                
        except json.JSONDecodeError as e:
            logger.error(f"Error parseando JSON: {e}")
            raise HTTPException(status_code=500, detail="Error en respuesta SOAP")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validando token: {e}")
        raise HTTPException(status_code=500, detail=f"Error validando token: {str(e)}")

    # Enviar a BD Imágenes
    try:
        contenido = await file.read()
        ext = Path(file.filename).suffix
        nombre_unico = f"{uuid.uuid4()}{ext}"
        
        files = {"file": (nombre_unico, contenido, file.content_type)}
        data = {"id_usuario": str(id_usuario)}

        r = requests.post(
            f"{DB_IMAGENES_URL}/imagenes/upload",
            files=files,
            data=data,
            timeout=10
        )
        logger.info(f"BD Imágenes status: {r.status_code}")
        logger.info(f"BD Imágenes response: {r.text}")

        if r.status_code != 200:
            raise HTTPException(
                status_code=500,
                detail=f"Error al subir imagen: {r.status_code} - {r.text[:200]}"
            )

        return r.json()

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al subir imagen: {e}")
        raise HTTPException(status_code=500, detail=f"Error al subir imagen: {str(e)}")