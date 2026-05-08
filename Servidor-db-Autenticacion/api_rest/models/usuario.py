from sqlalchemy import Column, Integer, String, TIMESTAMP, ForeignKey
from datetime import datetime
from models.rol import Base


class UsuarioAuth(Base):
    __tablename__ = "usuarioauth"

    id_usuario = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    salt = Column(String(255), nullable=False)
    fecha_creacion = Column(TIMESTAMP, default=datetime.utcnow)
    ultimo_login = Column(TIMESTAMP, nullable=True)
    estado = Column(String(50), default="activo")
    id_rol = Column(Integer, ForeignKey("usuariorol.id_rol", ondelete="RESTRICT"))
