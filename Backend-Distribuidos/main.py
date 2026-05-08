from fastapi import FastAPI
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
import logging
import time
from pathlib import Path
from routes import auth
from routes.imagen import router as imagen_router
from routes.procesamiento import router as procesamiento_router  # 👈 nuevo


LOG_FILE = Path(__file__).resolve().parent.parent / "latency_logs.txt"


def configure_logging() -> None:
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    file_handler_exists = any(
        isinstance(handler, logging.FileHandler)
        and Path(getattr(handler, "baseFilename", "")) == LOG_FILE
        for handler in root_logger.handlers
    )
    if not file_handler_exists:
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        root_logger.addHandler(file_handler)


configure_logging()
logger = logging.getLogger(__name__)


app = FastAPI(title="Backend Gateway")

# 🔧 Configuración de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],  # origen de tu Angular
    allow_credentials=True,
    allow_methods=["*"],  # permite todos los métodos (GET, POST, OPTIONS, etc.)
    allow_headers=["*"],  # permite todos los headers
)

# Rutas
app.include_router(auth.router)
app.include_router(imagen_router)
app.include_router(procesamiento_router)  # Para procesar lotes


@app.middleware("http")
async def request_timing_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    logger.info(
        "[LATENCY][Gateway] %s %s status=%s total_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response

if __name__ == "__main__":
    import uvicorn
    from config.settings import BACKEND_HOST, BACKEND_PORT
    print(f"🚀 Backend Gateway corriendo en http://{BACKEND_HOST}:{BACKEND_PORT}")
    uvicorn.run("main:app", host=BACKEND_HOST, port=BACKEND_PORT, reload=True)
