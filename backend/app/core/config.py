from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    # App Metadata
    APP_NAME: str = "JSONGenie"
    APP_VERSION: str = "2.0"
    API_PREFIX: str = "/api"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DEBUG: bool = True
    WATCH_ENABLED: bool = True
    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    
    # Ollama Configuration
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_TIMEOUT: int = 60
    
    # Gemini Bridge (Optional)
    GEMINI_BRIDGE_URL: str = "http://localhost:3001"
    USE_GEMINI: bool = False
    
    # File System
    WORKSPACE_DIR: str = "./workspace"
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30

    # Metadata directory for logs
    METADATA_DIR: Path = Path("./workspace/metadata")

    # CORS
    CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:3000"]

    # Agent Configuration
    AUTO_UPDATE_THRESHOLD: float = 0.9
    SUGGEST_THRESHOLD: float = 0.7
    DEBOUNCE_DELAY: float = 2.0

    # Database
    DATABASE_URL: str = "sqlite:///./jsongenie.db"
    
    class Config:
        env_file = ".env"

settings = Settings()