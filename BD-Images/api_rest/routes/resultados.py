# BD-IMAGES/routes/resultados.py

from fastapi import APIRouter, Depends, Request, Response, HTTPException, File, UploadFile, Form
from starlette.responses import FileResponse
from sqlalchemy.orm import Session
from models import Resultado
from database import SessionLocal
import xml.etree.ElementTree as ET
import json
import os
from pathlib import Path

router = APIRouter(prefix="/resultados")

# 📂 Directorio para guardar resultados procesados
RESULT_DIR = "resultados"
os.makedirs(RESULT_DIR, exist_ok=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ========================
# ENDPOINT PARA SUBIR RESULTADO (desde Coordinador)
# ========================
@router.post("/upload")
async def upload_resultado(
    id_imagen: int = Form(...),
    id_nodo: int = Form(...),
    formato: str = Form("png"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")

    ext = Path(file.filename).suffix or f".{formato.lower()}"
    nombre_unico = f"resultado_{id_imagen}_{id_nodo}{ext}"
    ruta_guardado = os.path.join(RESULT_DIR, nombre_unico)

    with open(ruta_guardado, "wb") as f:
        f.write(await file.read())

    ruta_http = f"http://localhost:5003/resultados/{nombre_unico}"

    nuevo = Resultado(
        id_imagen=id_imagen,
        id_nodo=id_nodo,
        ruta_resultado=ruta_http,
        formato=formato
    )
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)

    return {
        "id_resultado": nuevo.id_resultado,
        "ruta_resultado": ruta_http,
        "status": "OK"
    }

# ========================
# ENDPOINT PARA SERVIR RESULTADOS
# ========================
@router.get("/{filename}")
async def get_resultado(filename: str):
    ruta = os.path.join(RESULT_DIR, filename)
    if not os.path.exists(ruta):
        raise HTTPException(status_code=404, detail="Resultado no encontrado")
    return FileResponse(ruta)

# ========================
# ENDPOINT ANTIGUO: registrar resultado (solo metadatos, sin archivo)
# ========================
@router.post("/")
async def registrar_resultado(request: Request, db: Session = Depends(get_db)):
    print("📥 Recibida petición en /resultados")
    body = await request.body()
    print("📄 Contenido recibido:", body[:300])
    content_type = request.headers.get("content-type", "")
    
    if "application/json" in content_type:
        data = json.loads(body)
        id_imagen = data.get("id_imagen")
        id_nodo = data.get("id_nodo")
        ruta_resultado = data.get("ruta_resultado")
        formato = data.get("formato")
        
        if not id_imagen or not id_nodo or not ruta_resultado or not formato:
            raise HTTPException(status_code=400, detail="Faltan campos obligatorios")
        
        nuevo = Resultado(
            id_imagen=id_imagen,
            id_nodo=id_nodo,
            ruta_resultado=ruta_resultado,
            formato=formato
        )
        db.add(nuevo)
        db.commit()
        db.refresh(nuevo)
        
        return {
            "id_resultado": nuevo.id_resultado,
            "status": "OK"
        }
    
    else:
        # Manejo SOAP (mantenido por compatibilidad)
        try:
            root = ET.fromstring(body.decode("utf-8"))
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }

            id_imagen = int(root.find(".//tns:id_imagen", ns).text)
            id_nodo = int(root.find(".//tns:id_nodo", ns).text)
            ruta_resultado = root.find(".//tns:ruta_resultado", ns).text
            formato = root.find(".//tns:formato", ns).text

        except Exception as e:
            return Response(
                content=f"<error>XML inválido: {e}</error>",
                media_type="application/xml"
            )

        nuevo = Resultado(
            id_imagen=id_imagen,
            id_nodo=id_nodo,
            ruta_resultado=ruta_resultado,
            formato=formato
        )
        db.add(nuevo)
        db.commit()
        db.refresh(nuevo)

        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                          xmlns:tns="multi.soap.service">
           <soapenv:Header/>
           <soapenv:Body>
              <tns:registrar_resultadoResponse>
                 <tns:id_resultado>{nuevo.id_resultado}</tns:id_resultado>
                 <tns:status>OK</tns:status>
              </tns:registrar_resultadoResponse>
           </soapenv:Body>
        </soapenv:Envelope>"""

        return Response(content=soap_response, media_type="application/xml")