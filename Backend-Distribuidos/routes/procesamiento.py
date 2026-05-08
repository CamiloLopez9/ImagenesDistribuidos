# backend/routes/procesamiento.py
from fastapi import APIRouter, Header, HTTPException, Request
import requests
import xml.etree.ElementTree as ET
import json
import logging
import threading
from typing import Dict, Any
from config.settings import SOAP_APP_URL

router = APIRouter()
logger = logging.getLogger(__name__)

SOAP_URL = SOAP_APP_URL.replace("?wsdl", "")

# ✅ Almacenamiento temporal de resultados
processing_results: Dict[str, Any] = {}

@router.post("/procesar-lote")
async def procesar_lote(
    request: Request,
    authorization: str = Header(...)
):
    """
    Endpoint para procesar un lote de imágenes (asíncrono).
    """
    try:
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Token no válido")
        token = authorization[7:]

        lote_json_str = await request.body()
        lote_json_str = lote_json_str.decode('utf-8')
        logger.info(f"Lote JSON recibido: {lote_json_str}")

        if not lote_json_str.strip():
            raise HTTPException(status_code=400, detail="Lote JSON vacío")

        # Validar token con SOAP
        soap_body = f"""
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

        r = requests.post(SOAP_URL, data=soap_body, headers=headers, timeout=5)
        if r.status_code != 200:
            raise HTTPException(status_code=401, detail="Token inválido")

        root = ET.fromstring(r.text)
        ns = {'soap': 'http://schemas.xmlsoap.org/soap/envelope/', 'tns': 'multi.soap.service'}
        result_elem = root.find('.//tns:validar_tokenResult', ns)
        if result_elem is None:
            result_elem = root.find('.//tns:validar_tokenResponse/tns:validar_tokenResult', ns)

        if result_elem is None or result_elem.text is None:
            raise HTTPException(status_code=500, detail="Respuesta SOAP inválida")

        result_json = json.loads(result_elem.text)
        if not result_json.get("valido"):
            raise HTTPException(status_code=401, detail="Token inválido")

        # ✅ GENERAR ID ÚNICO PARA EL LOTE
        import uuid
        lote_id = str(uuid.uuid4())
        
        # ✅ INICIALIZAR EL ESTADO COMO PENDING
        processing_results[lote_id] = {"status": "pending", "message": "Procesamiento en curso"}
        
        # ✅ PROCESAR EN SEGUNDO PLANO
        def procesar_en_segundo_plano():
            try:
                soap_body = f"""
                <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                                xmlns:tns="multi.soap.service">
                    <soapenv:Header/>
                    <soapenv:Body>
                        <tns:procesar_lote>
                            <tns:token>{token}</tns:token>
                            <tns:lote_json><![CDATA[{lote_json_str}]]></tns:lote_json>
                        </tns:procesar_lote>
                    </soapenv:Body>
                </soapenv:Envelope>
                """

                logger.info(f"Enviando lote {lote_id} al SOAP...")
                r = requests.post(SOAP_URL, data=soap_body, headers=headers, timeout=300)
                logger.info(f"SOAP response status: {r.status_code}")
                logger.info(f"SOAP response body: {r.text}")

                if r.status_code == 200:
                    try:
                        # ✅ EXTRAER EL RESULTADO DEL XML SOAP
                        root = ET.fromstring(r.text)
                        ns = {'soap': 'http://schemas.xmlsoap.org/soap/envelope/', 'tns': 'multi.soap.service'}
                        result_elem = root.find('.//tns:procesar_loteResult', ns)
                        
                        if result_elem is not None and result_elem.text:
                            # ✅ EL RESULTADO ESTÁ EN EL TEXTO DEL ELEMENTO
                            resultado_json = result_elem.text.strip()
                            logger.info(f"Resultado JSON extraído: {resultado_json}")
                            
                            # Parsear el JSON
                            resultado = json.loads(resultado_json)
                            processing_results[lote_id] = {
                                "status": "completed",
                                "data": resultado
                            }
                            logger.info(f"Lote {lote_id} completado exitosamente")
                        else:
                            processing_results[lote_id] = {
                                "status": "error",
                                "error": "No se encontró procesar_loteResult en la respuesta SOAP"
                            }
                    except Exception as e:
                        logger.error(f"Error parseando respuesta SOAP: {e}")
                        processing_results[lote_id] = {
                            "status": "error",
                            "error": f"Error parseando respuesta: {str(e)}"
                        }
                else:
                    processing_results[lote_id] = {
                        "status": "error",
                        "error": f"Error SOAP: {r.text}"
                    }
                    
            except Exception as e:
                logger.error(f"Error en procesamiento asíncrono: {e}")
                processing_results[lote_id] = {
                    "status": "error",
                    "error": str(e)
                }

        # ✅ INICIAR EL HILO
        thread = threading.Thread(target=procesar_en_segundo_plano)
        thread.start()

        return {
            "status": "accepted",
            "lote_id": lote_id,
            "message": "Lote aceptado para procesamiento"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error en procesar_lote: {e}")
        raise HTTPException(status_code=500, detail=f"Error al procesar lote: {str(e)}")

@router.get("/procesar-lote/{lote_id}")
async def obtener_estado_lote(lote_id: str):
    """
    Endpoint para verificar el estado de un lote.
    """
    if lote_id in processing_results:
        return processing_results[lote_id]
    else:
        return {"status": "pending", "message": "Lote en cola o no existe"}