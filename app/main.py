from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import auth, conferencias, documentos

app = FastAPI(
    title="ConfereJá",
    description="Conferência obrigatória por código de barras - Gama Distribuidora de Tintas",
    version="0.1.0",
)

app.include_router(auth.router, prefix="/api")
app.include_router(documentos.router, prefix="/api")
app.include_router(conferencias.router, prefix="/api")


@app.get("/api/saude", tags=["infra"])
def saude():
    return {"status": "ok"}


_frontend = Path(__file__).resolve().parent.parent / "frontend"
if _frontend.is_dir():
    app.mount("/", StaticFiles(directory=_frontend, html=True), name="frontend")
