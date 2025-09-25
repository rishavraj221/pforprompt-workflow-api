"""FastAPI application for ComfyUI workflow backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from config import settings
from routers import workflows, health, websocket, conversations

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="ComfyUI Workflow Backend",
    description="Backend service for ComfyUI workflow chat interface",
    version="0.1.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)
app.include_router(workflows.router)
app.include_router(conversations.router)
app.include_router(websocket.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Welcome to ComfyUI Workflow Backend",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
        "conversations": "/conversations",
        "websocket": f"ws://{settings.api_host}:{settings.api_port}/ws/{{chat_id}}"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_debug
    )
