"""Conversation management routes."""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional

from db.models import Conversation, ConversationResponse, ConversationMessage
from services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversations"])

# Initialize conversation service
conversation_service = ConversationService()


@router.get("/{chat_id}", response_model=Conversation)
async def get_conversation(chat_id: str):
    """Get complete conversation by chat_id."""
    conversation = await conversation_service.get_conversation(chat_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return conversation


@router.get("/{chat_id}/summary", response_model=ConversationResponse)
async def get_conversation_summary(chat_id: str):
    """Get conversation summary by chat_id."""
    summary = await conversation_service.get_conversation_summary(chat_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return summary


@router.get("/{chat_id}/messages", response_model=List[ConversationMessage])
async def get_conversation_messages(
    chat_id: str,
    limit: Optional[int] = Query(None, description="Limit number of messages returned")
):
    """Get conversation messages with optional limit."""
    messages = await conversation_service.get_conversation_messages(chat_id, limit)
    if not messages:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return messages


@router.get("/", response_model=List[dict])
async def list_conversations():
    """List all conversations."""
    conversations = await conversation_service.list_conversations()
    return conversations


@router.get("/search", response_model=List[dict])
async def search_conversations(query: str = Query(..., description="Search query")):
    """Search conversations by message content."""
    results = await conversation_service.search_conversations(query)
    return results


@router.delete("/{chat_id}")
async def delete_conversation(chat_id: str):
    """Delete conversation by chat_id."""
    success = await conversation_service.delete_conversation(chat_id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return {"message": "Conversation deleted successfully"}


@router.get("/stats/count")
async def get_conversations_count():
    """Get total number of conversations."""
    count = await conversation_service.get_conversations_count()
    return {"total_conversations": count}
