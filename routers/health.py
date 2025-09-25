"""Health check routes."""

from fastapi import APIRouter
from db.models import HealthResponse
from db.database import workflow_storage, conversation_storage
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        # Test file storage
        workflows_count = await workflow_storage.get_workflows_count()
        conversations_count = await conversation_storage.get_conversations_count()
        
        return HealthResponse(
            status="healthy",
            workflows_count=workflows_count,
            conversations_count=conversations_count
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="unhealthy",
            workflows_count=0,
            conversations_count=0
        )


@router.get("/ready")
async def readiness_check():
    """Readiness check endpoint."""
    try:
        workflows_count = await workflow_storage.get_workflows_count()
        conversations_count = await conversation_storage.get_conversations_count()
        return {
            "status": "ready", 
            "workflows_count": workflows_count,
            "conversations_count": conversations_count
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return {"status": "not ready", "error": str(e)}
