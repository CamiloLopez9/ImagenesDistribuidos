from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Solicitud
import xml.etree.ElementTree as ET
import json

router = APIRouter(prefix="/solicitudes")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/")
async def crear_solicitud(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    
    # Si es JSON
    if "application/json" in content_type:
        import json
        data = json.loads(body)
        id_usuario = data.get("id_usuario")
        
        nueva = Solicitud(id_usuario=id_usuario)
        db.add(nueva)
        db.commit()
        db.refresh(nueva)
        
        return {
            "id_solicitud": nueva.id_solicitud,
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
            id_usuario = int(root.find(".//tns:id_usuario", ns).text)
        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        nueva = Solicitud(id_usuario=id_usuario)
        db.add(nueva)
        db.commit()
        db.refresh(nueva)

        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                        xmlns:tns="multi.soap.service">
            <soapenv:Header/>
            <soapenv:Body>
                <tns:crear_solicitudResponse>
                    <tns:id_solicitud>{nueva.id_solicitud}</tns:id_solicitud>
                    <tns:status>OK</tns:status>
                </tns:crear_solicitudResponse>
            </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")
    
    
    # Agregar a solicitudes_router.py

@router.put("/{id_solicitud}/estado")
async def actualizar_estado_solicitud(id_solicitud: int, request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    
    # Si es JSON
    if "application/json" in content_type:
        data = json.loads(body)
        estado = data.get("estado")
        
        if not estado:
            raise HTTPException(status_code=400, detail="Falta campo estado")
        
        solicitud = db.query(Solicitud).filter(Solicitud.id_solicitud == id_solicitud).first()
        if not solicitud:
            raise HTTPException(status_code=404, detail="Solicitud no encontrada")
        
        solicitud.estado = estado
        db.commit()
        
        return {
            "id_solicitud": id_solicitud,
            "estado": estado,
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
            estado = root.find(".//tns:estado", ns).text
        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )
        
        solicitud = db.query(Solicitud).filter(Solicitud.id_solicitud == id_solicitud).first()
        if not solicitud:
            return Response(
                content="<error>Solicitud no encontrada</error>",
                media_type="application/xml",
                status_code=404
            )
        
        solicitud.estado = estado
        db.commit()
        
        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                          xmlns:tns="multi.soap.service">
           <soapenv:Header/>
           <soapenv:Body>
              <tns:actualizar_estado_solicitudResponse>
                 <tns:id_solicitud>{id_solicitud}</tns:id_solicitud>
                 <tns:estado>{estado}</tns:estado>
                 <tns:status>OK</tns:status>
              </tns:actualizar_estado_solicitudResponse>
           </soapenv:Body>
        </soapenv:Envelope>"""
        
        return Response(content=soap_response, media_type="application/xml")