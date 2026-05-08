from fastapi import APIRouter, Depends, Request, Response, HTTPException
from sqlalchemy.orm import Session
from models import Log
from database import SessionLocal
from datetime import datetime
import xml.etree.ElementTree as ET
import json

router = APIRouter(prefix="/logs")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/")
async def registrar_log(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    
    # Si es JSON
    if "application/json" in content_type:
        data = json.loads(body)
        
        id_solicitud = data.get("id_solicitud")
        id_nodo = data.get("id_nodo")  # ← Cambiar aquí, sin default=0
        mensaje = data.get("mensaje")
        fecha = data.get("fecha")
        
        if not id_solicitud or not mensaje:
            raise HTTPException(status_code=400, detail="Faltan campos obligatorios")
        
        # Convertir 0 a None
        if id_nodo == 0:
            id_nodo = None
        
        fecha_dt = datetime.fromisoformat(fecha) if fecha else datetime.now()
        
        nuevo = Log(
            id_solicitud=id_solicitud,
            id_nodo=id_nodo,  # Puede ser None
            mensaje=mensaje,
            fecha=fecha_dt
        )
        db.add(nuevo)
        db.commit()
        db.refresh(nuevo)
        
        return {
            "id_log": nuevo.id_log,
            "status": "OK"
        }
    
    # Si es XML/SOAP
    else:
        try:
            root = ET.fromstring(body.decode("utf-8"))
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }

            id_solicitud = int(root.find(".//tns:id_solicitud", ns).text)
            id_nodo_node = root.find(".//tns:id_nodo", ns)
            id_nodo = int(id_nodo_node.text) if id_nodo_node is not None and id_nodo_node.text else None  # ← Cambiar aquí
            mensaje = root.find(".//tns:mensaje", ns).text
            fecha_node = root.find(".//tns:fecha", ns)
            fecha = fecha_node.text if fecha_node is not None else None
            
            # Convertir 0 a None
            if id_nodo == 0:
                id_nodo = None

        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        fecha_dt = datetime.fromisoformat(fecha) if fecha else datetime.now()
        
        nuevo = Log(
            id_solicitud=id_solicitud,
            id_nodo=id_nodo,  # Puede ser None
            mensaje=mensaje,
            fecha=fecha_dt
        )
        db.add(nuevo)
        db.commit()
        db.refresh(nuevo)

        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                          xmlns:tns="multi.soap.service">
           <soapenv:Header/>
           <soapenv:Body>
              <tns:registrar_logResponse>
                 <tns:id_log>{nuevo.id_log}</tns:id_log>
                 <tns:status>OK</tns:status>
              </tns:registrar_logResponse>
           </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")