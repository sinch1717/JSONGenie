"""
JSONGenie Backend - Main FastAPI Application
Provides REST endpoints for JSON-to-JOLT transformation using LLM-powered generation.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime
import logging

from app.config import settings
from app.routes import transform

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app with metadata for Swagger UI
app = FastAPI(
    title="JSONGenie API",
    description="""
    JSONGenie - AI-Powered JSON Transformation Engine
    
    Transform JSON data using natural language instructions. Automatically generates 
    JOLT specifications, validates transformations, and provides detailed explanations.
    
    ## Features
    * 🤖 Generate JOLT specs from natural language
    * ✅ Validate JOLT specifications
    * 🔍 Analyze and explain transformations
    * 👁️ Preview transformation results
    
    ## Endpoints
    * **Health Check**: Monitor service status
    * **Generate**: Create JOLT spec from instruction
    * **Validate**: Verify JOLT spec correctness
    * **Analyze**: Get detailed rule explanations
    * **Preview**: Test transformation output
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "JSONGenie Support",
        "url": "https://github.com/jsongenie/jsongenie",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(
    transform.router,
    prefix="/api",
    tags=["transformations"]
)


@app.get(
    "/health",
    tags=["system"],
    summary="Health check endpoint",
    description="Returns the current health status of the API and timestamp.",
    response_description="Health status and current ISO timestamp"
)
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    
    Returns:
        dict: Status and current timestamp
    """
    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "time": datetime.utcnow().isoformat() + "Z",
            "version": "1.0.0",
            "service": "JSONGenie Backend"
        }
    )


@app.get(
    "/",
    tags=["system"],
    summary="Root endpoint",
    description="Welcome message and API information"
)
async def root():
    """
    Root endpoint providing API information and quick links.
    
    Returns:
        dict: Welcome message and navigation links
    """
    return {
        "message": "Welcome to JSONGenie API",
        "description": "AI-Powered JSON Transformation Engine",
        "documentation": {
            "swagger_ui": "/docs",
            "redoc": "/redoc",
        },
        "endpoints": {
            "health": "/health",
            "generate": "/api/generate",
            "validate": "/api/validate",
            "analyze": "/api/analyze",
            "preview": "/api/preview"
        },
        "version": "1.0.0"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """
    Global exception handler for unhandled errors.
    
    Args:
        request: The incoming request
        exc: The exception raised
        
    Returns:
        JSONResponse: Error details
    """
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred. Please try again later.",
            "detail": str(exc) if settings.DEBUG else None
        }
    )


@app.on_event("startup")
async def startup_event():
    """
    Application startup event handler.
    Logs startup information and validates configuration.
    """
    logger.info("=" * 50)
    logger.info("JSONGenie Backend Starting...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug Mode: {settings.DEBUG}")
    logger.info(f"LLM Provider: {settings.LLM_PROVIDER}")
    logger.info(f"Host: {settings.APP_HOST}:{settings.APP_PORT}")
    logger.info("=" * 50)
    
    # Validate essential configuration
    if not settings.GEMINI_API_KEY and settings.LLM_PROVIDER == "gemini":
        logger.warning("⚠️  GEMINI_API_KEY not set. LLM features will not work.")
    else:
        logger.info("✅ Configuration validated successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Application shutdown event handler.
    Performs cleanup operations.
    """
    logger.info("JSONGenie Backend shutting down...")
    logger.info("Cleanup completed. Goodbye!")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.DEBUG,
        log_level="info"
    )