from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    # log_level: str = "INFO"
    LOG_LEVEL: str = "INFO"
    APP_NAME: str = "JsonGenie"
    APP_VERSION: str = "0.1.0"
    API_PREFIX: str = "/api/v1"
    METADATA_DIR: Path = Path("./metadata")

    # Ollama Configuration
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    
    # Gemini Bridge (Optional)
    GEMINI_BRIDGE_URL: str = "http://localhost:3001"
    USE_GEMINI: bool = False
    
    # File System
    WORKSPACE_DIR: str = "./workspace"
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30
    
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