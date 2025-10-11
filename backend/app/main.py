from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.api import websocket
from app.api import transform
from app.api import files
from app.services.ollama_service import ollama_service
from app.services.gemini_bridge import gemini_bridge
from app.utils.logger import get_logger
from app.api import gemini
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Ollama URL: {settings.OLLAMA_URL}")
    logger.info(f"Workspace: {settings.WORKSPACE_DIR}")
    
    # Check service availability
    ollama_available = await ollama_service.check_availability()
    gemini_available = await gemini_bridge.check_availability()
    
    logger.info(f"Ollama: {'✓ Available' if ollama_available else '✗ Unavailable'}")
    logger.info(f"Gemini Bridge: {'✓ Available' if gemini_available else '✗ Unavailable'}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(websocket.router, tags=["WebSocket"])
app.include_router(
    transform.router,
    prefix=f"{settings.API_PREFIX}/transform",
    tags=["Transformation"]
)
app.include_router(
    files.router,
    prefix=f"{settings.API_PREFIX}/files",
    tags=["Files"]
)

# Add Gemini router as shown in the image
app.include_router(gemini.router, prefix="/api", tags=["Gemini"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get(f"{settings.API_PREFIX}/status")
async def get_status():
    """Get service status"""
    ollama_available = await ollama_service.check_availability()
    gemini_available = await gemini_bridge.check_availability()
    
    return {
        "ollama": "online" if ollama_available else "offline",
        "gemini": "online" if gemini_available else "offline",
        "watcher": "active" if settings.WATCH_ENABLED else "disabled"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )