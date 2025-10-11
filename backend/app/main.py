from fastapi import FastAPI, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pathlib import Path
import asyncio

from app.core.config import settings
from app.core.websocket_manager import ConnectionManager, EventManager
from app.services.ollama_service import OllamaService
from app.services.file_watcher import FileWatcherAgent
from app.services.change_analyzer import ChangeAnalyzer
from app.services.decision_engine import DecisionEngine
from app.services.jolt_generator import JoltGenerator
from app.services.validation_service import ValidationService
from app.services.metadata_manager import MetadataManager
from app.api import transform, files
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Global instances
connection_manager = ConnectionManager()
event_manager = EventManager(connection_manager)
file_watcher_task = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager - starts/stops file watcher agent
    """
    global file_watcher_task
    
    logger.info("🚀 Starting JSONGenie backend...")
    
    # Initialize services
    ollama_service = OllamaService()
    change_analyzer = ChangeAnalyzer()
    decision_engine = DecisionEngine()
    jolt_generator = JoltGenerator(ollama_service)
    validation_service = ValidationService()
    metadata_manager = MetadataManager()
    
    # Initialize file watcher agent
    workspace_path = Path(settings.WORKSPACE_DIR)
    file_watcher = FileWatcherAgent(
        workspace_path=workspace_path,
        event_manager=event_manager,
        change_analyzer=change_analyzer,
        decision_engine=decision_engine,
        jolt_generator=jolt_generator,
        validation_service=validation_service,
        metadata_manager=metadata_manager
    )
    
    # Start file watcher in background
    file_watcher_task = asyncio.create_task(file_watcher.start())
    logger.info("🤖 File watcher agent started")
    
    # Store instances in app state
    app.state.ollama = ollama_service
    app.state.file_watcher = file_watcher
    app.state.event_manager = event_manager
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down...")
    if file_watcher_task:
        file_watcher_task.cancel()
        try:
            await file_watcher_task
        except asyncio.CancelledError:
            pass

# Create FastAPI app
app = FastAPI(
    title="JSONGenie API",
    description="Agentic JSON transformation with adaptive JOLT generation",
    version="2.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(transform.router, prefix="/api", tags=["Transformation"])
app.include_router(files.router, prefix="/api", tags=["Files"])

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time updates
    """
    await connection_manager.connect(websocket)
    
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            
            # Handle client messages if needed
            # For now, just echo back
            await websocket.send_json({
                "type": "echo",
                "message": f"Received: {data}"
            })
    
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
        logger.info("Client disconnected")

# Health check
@app.get("/api/health")
async def health_check():
    """Health check with service status"""
    
    # Check Ollama
    ollama_healthy = await app.state.ollama.check_health()
    
    return {
        "status": "healthy",
        "services": {
            "ollama": "connected" if ollama_healthy else "disconnected",
            "file_watcher": "active" if file_watcher_task and not file_watcher_task.done() else "inactive",
            "websocket": f"{len(connection_manager.active_connections)} connections"
        },
        "version": "2.0.0"
    }

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "JSONGenie v2.0 - Agentic JSON Transformation",
        "features": [
            "Autonomous file system monitoring",
            "Adaptive JOLT generation",
            "Real-time WebSocket updates",
            "Ollama-powered (local LLM)"
        ],
        "docs": "/docs",
        "websocket": "/ws"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )