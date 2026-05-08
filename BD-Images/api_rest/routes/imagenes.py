from fastapi import APIRouter, Depends, Request, Response, HTTPException, File, UploadFile, Form
from starlette.responses import FileResponse  # ✅ CORRECTO
from sqlalchemy.orm import Session
from models import Imagen, Solicitud
from database import SessionLocal
from datetime import datetime
import xml.etree.ElementTree as ET
import os
import uuid
from pathlib import Path

router = APIRouter(prefix="/imagenes")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ========================
# ENDPOINT PARA SUBIR IMAGEN (desde Backend)
# ========================
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload")
async def subir_imagen(
    id_solicitud: int = Form(None),
    id_usuario: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")

        # ✅ GENERAR NOMBRE ÚNICO SIN ESPACIOS
        ext = Path(file.filename).suffix
        nombre_unico = f"{uuid.uuid4()}{ext}"
        ruta_archivo = os.path.join(UPLOAD_DIR, nombre_unico)

        # Guardar archivo
        with open(ruta_archivo, "wb") as f:
            f.write(await file.read())

        # Registrar imagen con URL HTTP (sin espacios)
        ruta_http = f"http://localhost:5003/imagenes/{nombre_unico}"
        nueva_imagen = Imagen(
            id_solicitud=id_solicitud,
            nombre_archivo=file.filename,  # Nombre original para mostrar
            ruta_original=ruta_http,       # URL sin espacios para procesar
            fecha_recepcion=datetime.now()
        )
        db.add(nueva_imagen)
        db.commit()
        db.refresh(nueva_imagen)

        return {
            "id_imagen": nueva_imagen.id_imagen,
            "id_solicitud": id_solicitud,
            "nombre_original": file.filename,  # Para el frontend
            "ruta_guardada": ruta_archivo,
            "ruta_http": ruta_http,           # Sin espacios
            "status": "OK"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ========================
# ENDPOINT PARA SERVIR IMÁGENES
# ========================
@router.get("/{filename}")
async def get_imagen(filename: str):
    """Sirve imágenes desde la carpeta uploads"""
    ruta = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(ruta):
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    return FileResponse(ruta)

# ========================
# ENDPOINT PARA REGISTRAR IMAGEN (desde SOAP)
# ========================
@router.post("/")
async def registrar_imagen(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    
    # Si es JSON
    if "application/json" in content_type:
        import json
        data = json.loads(body)
        
        id_solicitud = data.get("id_solicitud")
        nombre_archivo = data.get("nombre_archivo")
        ruta_original = data.get("ruta_original")
        fecha_recepcion = data.get("fecha_recepcion")
        
        if not id_solicitud or not nombre_archivo or not ruta_original:
            raise HTTPException(status_code=400, detail="Faltan campos obligatorios")
        
        fecha_recepcion_dt = datetime.fromisoformat(fecha_recepcion) if fecha_recepcion else datetime.now()
        
        nueva = Imagen(
            id_solicitud=id_solicitud,
            nombre_archivo=nombre_archivo,
            ruta_original=ruta_original,
            fecha_recepcion=fecha_recepcion_dt
        )
        
        db.add(nueva)
        db.commit()
        db.refresh(nueva)
        
        return {
            "id_imagen": nueva.id_imagen,
            "status": "OK"
        }
    
    # Si es XML/SOAP
    else:
        body_text = body.decode("utf-8")
        print("=== XML recibido en /imagenes ===")
        print(body_text)

        try:
            root = ET.fromstring(body_text)
            ns = {
                "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
                "tns": "multi.soap.service"
            }

            def get_text(root, path, ns):
                node = root.find(path, ns)
                return node.text.strip() if node is not None and node.text else None

            id_solicitud = get_text(root, ".//tns:id_solicitud", ns)
            nombre_archivo = get_text(root, ".//tns:nombre_archivo", ns)
            ruta_original = get_text(root, ".//tns:ruta_original", ns)
            fecha_recepcion = get_text(root, ".//tns:fecha_recepcion", ns)

            if not id_solicitud or not nombre_archivo or not ruta_original:
                return Response(
                    content="<error>Faltan campos obligatorios en el XML</error>",
                    media_type="application/xml",
                    status_code=400
                )

            id_solicitud = int(id_solicitud)
            fecha_recepcion_dt = datetime.fromisoformat(fecha_recepcion) if fecha_recepcion else datetime.now()

            nueva = Imagen(
                id_solicitud=id_solicitud,
                nombre_archivo=nombre_archivo,
                ruta_original=ruta_original,
                fecha_recepcion=fecha_recepcion_dt
            )

            db.add(nueva)
            db.commit()
            db.refresh(nueva)

            soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
            <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                            xmlns:tns="multi.soap.service">
                <soapenv:Header/>
                <soapenv:Body>
                    <tns:registrar_imagenResponse>
                        <tns:id_imagen>{nueva.id_imagen}</tns:id_imagen>
                        <tns:status>OK</tns:status>
                    </tns:registrar_imagenResponse>
                </soapenv:Body>
            </soapenv:Envelope>"""

            return Response(content=soap_response, media_type="application/xml")

        except Exception as e:
            return Response(
                content=f"<error>XML inválido o error interno: {e}</error>",
                media_type="application/xml",
                status_code=400
            )

# ========================
# ENDPOINT ANTIGUO (opcional, para compatibilidad)
# ========================
@router.post("/subir")
async def subir_imagen_simple(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Endpoint antiguo para subir imágenes sin solicitud"""
    try:
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="El archivo no es una imagen válida.")

        nombre_archivo = file.filename
        ruta_guardado = os.path.join(UPLOAD_DIR, nombre_archivo)

        with open(ruta_guardado, "wb") as f:
            f.write(await file.read())

        nueva = Imagen(
            nombre_archivo=nombre_archivo,
            ruta_original=f"http://localhost:5003/imagenes/{nombre_archivo}",  # ← URL HTTP
            fecha_recepcion=datetime.now(),
            id_solicitud=None
        )
        db.add(nueva)
        db.commit()
        db.refresh(nueva)

        return {
            "status": "OK",
            "id_imagen": nueva.id_imagen,
            "nombre_archivo": nombre_archivo,
            "ruta_original": f"http://localhost:5003/imagenes/{nombre_archivo}",
            "fecha_recepcion": nueva.fecha_recepcion.isoformat()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al subir la imagen: {e}")