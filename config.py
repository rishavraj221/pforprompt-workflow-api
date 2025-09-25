"""Configuration settings for the ComfyUI workflow backend."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = True
    
    # WebSocket Configuration
    websocket_port: int = 8001
    
    # File Storage Configuration
    workflows_dir: str = "workflows"
    conversations_dir: str = "conversation_data"
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    
    # OpenAI Configuration
    openai_api_key: str = "your-openai-api-key-here"
    openai_model: str 
    openai_temperature: float = 0.7
    
    # ComfyUI API Configuration
    comfyui_api_url: str = "http://localhost:8188"
    comfyui_auth_token: str = ""
    comfyui_api_key: str = ""
    comfyui_frontend_version: str = "1.0.0"
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
