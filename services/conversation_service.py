"""Conversation service for managing chat conversations."""

from typing import List, Optional, Dict, Any
from datetime import datetime

from db.models import Conversation, ConversationMessage, ConversationResponse
from db.database import conversation_storage


class ConversationService:
    """Service class for conversation management."""
    
    def __init__(self):
        pass
    
    async def get_conversation(self, chat_id: str) -> Optional[Conversation]:
        """Get conversation by chat_id."""
        return await conversation_storage.load_conversation(chat_id)
    
    async def add_message(self, chat_id: str, message: str, sender: str, message_type: str = "chat_message") -> bool:
        """Add a message to conversation."""
        conversation_message = ConversationMessage(
            message=message,
            sender=sender,
            message_type=message_type
        )
        return await conversation_storage.add_message(chat_id, conversation_message)
    
    async def update_workflow_data(self, chat_id: str, workflow_analysis: Dict[str, Any] = None, workflow_inputs: Dict[str, Any] = None) -> bool:
        """Update workflow analysis and inputs for a conversation."""
        return await conversation_storage.update_workflow_data(chat_id, workflow_analysis, workflow_inputs)
    
    async def get_conversation_summary(self, chat_id: str) -> Optional[ConversationResponse]:
        """Get conversation summary."""
        conversation = await self.get_conversation(chat_id)
        if not conversation:
            return None
        
        last_message = conversation.messages[-1] if conversation.messages else None
        
        return ConversationResponse(
            chat_id=conversation.chat_id,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            message_count=len(conversation.messages),
            last_message=last_message
        )
    
    async def list_conversations(self) -> List[Dict[str, Any]]:
        """List all conversations."""
        return await conversation_storage.list_conversations()
    
    async def delete_conversation(self, chat_id: str) -> bool:
        """Delete conversation."""
        return await conversation_storage.delete_conversation(chat_id)
    
    async def get_conversations_count(self) -> int:
        """Get count of conversations."""
        return await conversation_storage.get_conversations_count()
    
    async def get_conversation_messages(self, chat_id: str, limit: Optional[int] = None) -> List[ConversationMessage]:
        """Get conversation messages with optional limit."""
        conversation = await self.get_conversation(chat_id)
        if not conversation:
            return []
        
        messages = conversation.messages
        if limit:
            messages = messages[-limit:]  # Get last N messages
        
        return messages
    
    async def search_conversations(self, query: str) -> List[Dict[str, Any]]:
        """Search conversations by message content."""
        all_conversations = await self.list_conversations()
        matching_conversations = []
        
        for conv_info in all_conversations:
            conversation = await self.get_conversation(conv_info["chat_id"])
            if conversation:
                # Search in messages
                for message in conversation.messages:
                    if query.lower() in message.message.lower():
                        matching_conversations.append({
                            **conv_info,
                            "matching_message": message.message,
                            "message_timestamp": message.timestamp
                        })
                        break
        
        return matching_conversations
