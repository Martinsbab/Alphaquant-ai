"""
AlphaQuant AI - Presentation Layer FastAPI Application

Main web app entry point configuring OpenAPI specifications, CORSMiddleware,
REST routers, WebSocket endpoints, and static web trading terminal files.
"""

from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from alphaquant.config.settings import get_settings
from alphaquant.presentation.api.routes import v1_router

app = FastAPI(
    title="AlphaQuant AI - Trading Platform as a Service (PaaS) API",
    description="Staging integration API. Trading execution and account streams are currently unavailable.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().api.cors_origins,
    allow_credentials=get_settings().api.cors_allow_credentials,
    allow_methods=get_settings().api.cors_allow_methods,
    allow_headers=get_settings().api.cors_allow_headers,
)

app.include_router(v1_router)

# Mount Static Files for Institutional Web Trading Terminal
web_dir = Path(__file__).parent.parent / "web"
if web_dir.exists():
    app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")


@app.get("/", tags=["Terminal UI"])
def get_terminal_ui():
    """Serves the institutional Web Trading Terminal dashboard."""
    index_file = web_dir / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "AlphaQuant AI PaaS Engine Running"}


@app.get("/health", tags=["Health"])
def root_health_check():
    """Root health check endpoint."""
    return {"status": "DEGRADED", "service": "AlphaQuant AI PaaS Engine", "version": "1.0.0"}
