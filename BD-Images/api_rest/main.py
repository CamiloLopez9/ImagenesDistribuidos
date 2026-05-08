from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from routes import solicitudes, imagenes, transformaciones, resultados, nodos, logs, subir_imagen
import os
from routes.imagenes import router as imagenes_router


os.makedirs("uploads", exist_ok=True)

app = FastAPI(title="API BancoDeImagenes")

# === MONTAJE DE RUTAS ===
app.include_router(solicitudes.router)
app.include_router(imagenes.router)
app.include_router(transformaciones.router)
app.include_router(resultados.router)
app.include_router(nodos.router)
app.include_router(logs.router)
app.include_router(subir_imagen.router)
app.include_router(imagenes_router)

# === SERVIR ARCHIVOS ESTÁTICOS ===
# Construye la ruta absoluta al directorio de imágenes
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "imagenes")

# Si no existe la carpeta, la crea automáticamente
os.makedirs(IMAGES_DIR, exist_ok=True)

# Montar la carpeta /imagenes para que sea accesible vía HTTP
app.mount("/imagenes", StaticFiles(directory=IMAGES_DIR), name="imagenes")
app.mount("/imagenes", StaticFiles(directory="uploads"), name="imagenes")


print(f"[INFO] Servidor FastAPI sirviendo imágenes desde: {IMAGES_DIR}")
