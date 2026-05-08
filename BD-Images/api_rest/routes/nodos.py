from fastapi import APIRouter, Depends, Request, Response, HTTPException
from sqlalchemy.orm import Session
from models import Nodo
from database import SessionLocal
import xml.etree.ElementTree as ET
import json

router = APIRouter(prefix="/nodos")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/estado")
async def obtener_estado(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    
    # Si es JSON
    if "application/json" in content_type:
        data = json.loads(body)
        nombre = data.get("nombre")
        
        if not nombre:
            raise HTTPException(status_code=400, detail="Falta campo nombre")
        
        nodo = db.query(Nodo).filter(Nodo.nombre == nombre).first()
        estado = nodo.estado if nodo else "desconocido"
        
        return {"estado": estado}
    
    # Si es XML/SOAP
    else:
        try:
            root = ET.fromstring(body.decode("utf-8"))
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }
            nombre = root.find(".//tns:nombre", ns).text
        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        nodo = db.query(Nodo).filter(Nodo.nombre == nombre).first()
        estado = nodo.estado if nodo else "desconocido"

        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                          xmlns:tns="multi.soap.service">
           <soapenv:Header/>
           <soapenv:Body>
              <tns:obtener_estadoResponse>
                 <tns:estado>{estado}</tns:estado>
              </tns:obtener_estadoResponse>
           </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")


@router.post("/id")
async def obtener_id(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    
    # Si es JSON
    if "application/json" in content_type:
        data = json.loads(body)
        nombre = data.get("nombre")
        
        if not nombre:
            raise HTTPException(status_code=400, detail="Falta campo nombre")
        
        nodo = db.query(Nodo).filter(Nodo.nombre == nombre).first()
        id_nodo = nodo.id_nodo if nodo else None
        
        if not id_nodo:
            raise HTTPException(status_code=404, detail="Nodo no encontrado")
        
        return {"id_nodo": id_nodo}
    
    # Si es XML/SOAP
    else:
        try:
            root = ET.fromstring(body.decode("utf-8"))
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }
            nombre = root.find(".//tns:nombre", ns).text
        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        nodo = db.query(Nodo).filter(Nodo.nombre == nombre).first()
        id_nodo = nodo.id_nodo if nodo else ""

        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                          xmlns:tns="multi.soap.service">
           <soapenv:Header/>
           <soapenv:Body>
              <tns:obtener_idResponse>
                 <tns:id_nodo>{id_nodo}</tns:id_nodo>
              </tns:obtener_idResponse>
           </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")
    
# En routes/nodos.py - AGREGAR estos endpoints GET

@router.get("/estado/{nombre}")
async def obtener_estado_get(nombre: str, db: Session = Depends(get_db)):
    """Endpoint GET para consultar estado de un nodo"""
    nodo = db.query(Nodo).filter(Nodo.nombre == nombre).first()
    if not nodo:
        return {"estado": "inactivo"}
    
    return {"estado": nodo.estado}

@router.get("/id/{nombre}")
async def obtener_id_get(nombre: str, db: Session = Depends(get_db)):
    """Endpoint GET para consultar ID de un nodo"""
    nodo = db.query(Nodo).filter(Nodo.nombre == nombre).first()
    if not nodo:
        raise HTTPException(status_code=404, detail="Nodo no encontrado")
    
    return {"id_nodo": nodo.id_nodo}