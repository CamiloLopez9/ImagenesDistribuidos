import os
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from models import Imagen
from database import SessionLocal

router = APIRouter(prefix="/imagenes", tags=["imagenes"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

UPLOAD_DIR = os.path.join(os.getcwd(), "imagenes")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/subir")
async def subir_imagen(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="El archivo no es una imagen válida.")

        nombre_archivo = file.filename
        ruta_guardado = os.path.join(UPLOAD_DIR, nombre_archivo)

        with open(ruta_guardado, "wb") as f:
            f.write(await file.read())

        nueva = Imagen(
            nombre_archivo=nombre_archivo,
            ruta_original=f"/imagenes/{nombre_archivo}",
            fecha_recepcion=datetime.now(),
            id_solicitud=None  # aún no asociada a ninguna solicitud
        )
        db.add(nueva)
        db.commit()
        db.refresh(nueva)

        return {
            "status": "OK",
            "id_imagen": nueva.id_imagen,
            "nombre_archivo": nombre_archivo,
            "ruta_original": f"/imagenes/{nombre_archivo}",
            "fecha_recepcion": nueva.fecha_recepcion.isoformat()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al subir la imagen: {e}")
