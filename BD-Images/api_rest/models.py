# models.py
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Solicitud(Base):
    __tablename__ = "solicitud"
    id_solicitud = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, nullable=False)
    fecha_creacion = Column(TIMESTAMP, default=datetime.utcnow)
    estado = Column(String(50), default="pendiente")

class Imagen(Base):
    __tablename__ = "imagen"
    id_imagen = Column(Integer, primary_key=True, index=True)
    id_solicitud = Column(Integer, ForeignKey("solicitud.id_solicitud", ondelete="CASCADE"))
    nombre_archivo = Column(String(255), nullable=False)
    ruta_original = Column(String(500), nullable=False)
    fecha_recepcion = Column(TIMESTAMP, default=datetime.utcnow)
    fecha_conversion = Column(TIMESTAMP, nullable=True)
    #estado = Column(String(50), default="pendiente")

class Transformacion(Base):
    __tablename__ = "transformacion"
    id_transformacion = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False)
    descripcion = Column(Text)

class ImagenTransformacion(Base):
    __tablename__ = "imagen_transformacion"
    id_imagen = Column(Integer, ForeignKey("imagen.id_imagen", ondelete="CASCADE"), primary_key=True)
    id_transformacion = Column(Integer, ForeignKey("transformacion.id_transformacion", ondelete="CASCADE"), primary_key=True)
    parametros = Column(JSON)

class Nodo(Base):
    __tablename__ = "nodo"
    id_nodo = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False)
    direccion_ip = Column(String(50), nullable=False)
    estado = Column(String(50), nullable=False)

class Resultado(Base):
    __tablename__ = "resultado"
    id_resultado = Column(Integer, primary_key=True, index=True)
    id_imagen = Column(Integer, ForeignKey("imagen.id_imagen", ondelete="CASCADE"))
    id_nodo = Column(Integer, ForeignKey("nodo.id_nodo", ondelete="CASCADE"))
    ruta_resultado = Column(String(500), nullable=False)
    formato = Column(String(50), nullable=False)

class Log(Base):
    __tablename__ = "log"
    id_log = Column(Integer, primary_key=True, index=True)
    id_solicitud = Column(Integer, ForeignKey("solicitud.id_solicitud", ondelete="CASCADE"))
    id_nodo = Column(Integer, ForeignKey("nodo.id_nodo", ondelete="CASCADE"))
    fecha = Column(TIMESTAMP, default=datetime.utcnow)
    mensaje = Column(Text, nullable=False)
