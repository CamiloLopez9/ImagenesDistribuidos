from fastapi import APIRouter, Depends, Request, Response, HTTPException
from sqlalchemy.orm import Session
from models import Transformacion, ImagenTransformacion
from database import SessionLocal
import xml.etree.ElementTree as ET
import json

router = APIRouter(prefix="/transformaciones")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/")
async def registrar_transformacion(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    
    # Si es JSON
    if "application/json" in content_type:
        data = json.loads(body)
        
        id_imagen = data.get("id_imagen")
        nombre = data.get("nombre")
        parametros = data.get("parametros")
        
        if not id_imagen or not nombre:
            raise HTTPException(status_code=400, detail="Faltan campos obligatorios")
        
        # Si parametros es string JSON, parsearlo
        if isinstance(parametros, str):
            try:
                parametros = json.loads(parametros)
            except:
                parametros = {"raw": parametros}
        
        # Buscar o crear transformación
        trans = db.query(Transformacion).filter(Transformacion.nombre == nombre).first()
        if not trans:
            trans = Transformacion(nombre=nombre, descripcion="")
            db.add(trans)
            db.commit()
            db.refresh(trans)
        
        # Registrar relación imagen-transformación
        rel = ImagenTransformacion(
            id_imagen=id_imagen,
            id_transformacion=trans.id_transformacion,
            parametros=parametros
        )
        db.add(rel)
        db.commit()
        
        return {
            "id_transformacion": trans.id_transformacion,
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

            # Extraer campos desde el XML
            id_imagen = int(root.find(".//tns:id_imagen", ns).text)
            nombre = root.find(".//tns:nombre", ns).text
            parametros_node = root.find(".//tns:parametros", ns)

            # Si hay parámetros, parsearlos como texto JSON dentro de CDATA
            parametros = None
            if parametros_node is not None and parametros_node.text:
                try:
                    parametros = json.loads(parametros_node.text)
                except Exception:
                    parametros = {"raw": parametros_node.text}

        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        # Buscar o crear transformación
        trans = db.query(Transformacion).filter(Transformacion.nombre == nombre).first()
        if not trans:
            trans = Transformacion(nombre=nombre, descripcion="")
            db.add(trans)
            db.commit()
            db.refresh(trans)

        # Registrar relación imagen-transformación
        rel = ImagenTransformacion(
            id_imagen=id_imagen,
            id_transformacion=trans.id_transformacion,
            parametros=parametros
        )
        db.add(rel)
        db.commit()

        # Construir respuesta SOAP/XML
        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                        xmlns:tns="multi.soap.service">
            <soapenv:Header/>
            <soapenv:Body>
                <tns:registrar_transformacionResponse>
                    <tns:id_transformacion>{trans.id_transformacion}</tns:id_transformacion>
                    <tns:status>OK</tns:status>
                </tns:registrar_transformacionResponse>
            </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")