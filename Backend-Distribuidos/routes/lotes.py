from fastapi import APIRouter
from pydantic import BaseModel
from services.soap_client import client
import json

router = APIRouter(prefix="/lotes", tags=["lotes"])

class ImagenIn(BaseModel):
    nombre: str
    ruta: str
    transformaciones: list

class LoteIn(BaseModel):
    token: str
    imagenes: list[ImagenIn]

@router.post("/procesar")
def procesar_lote(data: LoteIn):
    # Convertir a JSON string para enviar al SOAP
    payload = [imagen.dict() for imagen in data.imagenes]
    resultado = client.service.procesar_lote(data.token, json.dumps(payload))
    return json.loads(resultado)

@router.get("/{id_solicitud}/resultados")
def consultar_resultados(id_solicitud: int):
    resultado = client.service.consultar_resultados(str(id_solicitud))
    return json.loads(resultado)
