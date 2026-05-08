from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    id_rol: int = 1

class AuthResponse(BaseModel):
    success: bool
    message: str
    id_usuario: int | None = None
