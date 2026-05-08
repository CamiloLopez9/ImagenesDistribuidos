# routes/auth.py
from fastapi import APIRouter
from pydantic import BaseModel
from services.soap_client import login_user_with_details, register_user, logout_user
import logging
import time

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

class LoginIn(BaseModel):
    username: str
    password: str

class LoginOut(BaseModel):
    valido: bool
    id_usuario: int | None = None
    token: str | None = None

class RegisterIn(BaseModel):
    username: str
    email: str
    password: str
    id_rol: int = 1

@router.post("/login", response_model=LoginOut)
def login(data: LoginIn):
    start = time.perf_counter()
    valido, id_usuario, token = login_user_with_details(data.username, data.password)
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "[LATENCY][Gateway][login] usuario=%s total_ms=%.2f valido=%s",
        data.username,
        elapsed_ms,
        valido,
    )
    return LoginOut(valido=valido, id_usuario=id_usuario, token=token)

@router.post("/register")
def register(data: RegisterIn):
    result = register_user(data.username, data.email, data.password, data.id_rol)
    return {"resultado": result}

@router.post("/logout")
def logout():
    result = logout_user()
    return {"resultado": result}