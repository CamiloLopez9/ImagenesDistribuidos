# roles.py
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from models import UsuarioRol
from config.database import SessionLocal

router = APIRouter(prefix="/roles")

class RolIn(BaseModel):
    nombre: str
    descripcion: str = ""

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/")
def listar_roles(db: Session = Depends(get_db)):
    roles = db.query(UsuarioRol).all()
    return [{"id_rol": r.id_rol, "nombre": r.nombre, "descripcion": r.descripcion} for r in roles]

@router.post("/")
def crear_rol(data: RolIn, db: Session = Depends(get_db)):
    nuevo = UsuarioRol(nombre=data.nombre, descripcion=data.descripcion)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return {"id_rol": nuevo.id_rol}
