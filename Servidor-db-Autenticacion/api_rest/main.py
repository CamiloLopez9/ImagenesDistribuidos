from fastapi import FastAPI
from fastapi import Request
import logging
import time
from pathlib import Path
from routes import health, usuarios, roles

app = FastAPI(title="API Autenticación Usuarios")

LOG_FILE = Path(__file__).resolve().parent.parent.parent / "latency_logs.txt"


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


@app.middleware("http")
async def request_timing_middleware(request: Request, call_next):
	start = time.perf_counter()
	response = await call_next(request)
	elapsed_ms = (time.perf_counter() - start) * 1000
	response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
	logger.info(
		"[LATENCY][AuthAPI] %s %s status=%s total_ms=%.2f",
		request.method,
		request.url.path,
		response.status_code,
		elapsed_ms,
	)
	return response

app.include_router(health.router)
app.include_router(usuarios.router)
app.include_router(roles.router)
