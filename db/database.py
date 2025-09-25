"""File storage and workflow management."""

import os
import json
import aiofiles
from pathlib import Path
from typing import Dict, Any, Optional, TYPE_CHECKING
from datetime import datetime
from config import settings
import logging

if TYPE_CHECKING:
    from .models import Conversation, ConversationMessage

logger = logging.getLogger(__name__)


class WorkflowStorage:
    """File-based workflow storage manager."""
    
    def __init__(self):
        self.workflows_dir = Path(settings.workflows_dir)
        self.workflows_dir.mkdir(exist_ok=True)
    
    async def save_workflow(self, chat_id: str, workflow_data: Dict[str, Any]) -> str:
        """Save workflow JSON to file."""
        filename = f"{chat_id}.json"
        filepath = self.workflows_dir / filename
        
        async with aiofiles.open(filepath, 'w') as f:
            await f.write(json.dumps(workflow_data, indent=2))
        
        logger.info(f"Workflow saved for chat_id: {chat_id}")
        return str(filepath)
    
    async def load_workflow(self, chat_id: str) -> Optional[Dict[str, Any]]:
        """Load workflow JSON from file."""
        filename = f"{chat_id}.json"
        filepath = self.workflows_dir / filename
        
        if not filepath.exists():
            return None
        
        async with aiofiles.open(filepath, 'r') as f:
            content = await f.read()
            return json.loads(content)
    
    async def delete_workflow(self, chat_id: str) -> bool:
        """Delete workflow file."""
        filename = f"{chat_id}.json"
        filepath = self.workflows_dir / filename
        
        if filepath.exists():
            filepath.unlink()
            logger.info(f"Workflow deleted for chat_id: {chat_id}")
            return True
        return False
    
    async def list_workflows(self) -> list:
        """List all workflow files."""
        workflow_files = []
        for file_path in self.workflows_dir.glob("*.json"):
            workflow_files.append({
                "chat_id": file_path.stem,
                "filename": file_path.name,
                "size": file_path.stat().st_size,
                "modified": file_path.stat().st_mtime
            })
        return workflow_files
    
    async def get_workflows_count(self) -> int:
        """Get count of workflow files."""
        return len(list(self.workflows_dir.glob("*.json")))


class ConversationStorage:
    """File-based conversation storage manager."""
    
    def __init__(self):
        self.conversations_dir = Path(settings.conversations_dir)
        self.conversations_dir.mkdir(exist_ok=True)
    
    async def save_conversation(self, conversation: 'Conversation') -> str:
        """Save conversation to file."""
        filename = f"{conversation.chat_id}.json"
        filepath = self.conversations_dir / filename
        
        async with aiofiles.open(filepath, 'w') as f:
            await f.write(json.dumps(conversation.dict(), indent=2, default=str))
        
        logger.info(f"Conversation saved for chat_id: {conversation.chat_id}")
        return str(filepath)
    
    async def load_conversation(self, chat_id: str) -> Optional['Conversation']:
        """Load conversation from file."""
        filename = f"{chat_id}.json"
        filepath = self.conversations_dir / filename
        
        if not filepath.exists():
            return None
        
        async with aiofiles.open(filepath, 'r') as f:
            content = await f.read()
            data = json.loads(content)
            from .models import Conversation
            return Conversation(**data)
    
    async def add_message(self, chat_id: str, message: 'ConversationMessage') -> bool:
        """Add a message to existing conversation."""
        conversation = await self.load_conversation(chat_id)
        
        if not conversation:
            # Create new conversation
            from .models import Conversation
            conversation = Conversation(chat_id=chat_id)
        
        conversation.messages.append(message)
        conversation.updated_at = datetime.utcnow()
        
        await self.save_conversation(conversation)
        return True
    
    async def update_workflow_data(self, chat_id: str, workflow_analysis: Dict[str, Any] = None, workflow_inputs: Dict[str, Any] = None, workflow_results: Dict[str, Any] = None) -> bool:
        """Update workflow analysis, inputs, and results for a conversation."""
        conversation = await self.load_conversation(chat_id)
        
        if not conversation:
            # Create new conversation
            from .models import Conversation
            conversation = Conversation(chat_id=chat_id)
        
        if workflow_analysis:
            conversation.workflow_analysis = workflow_analysis
        if workflow_inputs:
            conversation.workflow_inputs = workflow_inputs
        if workflow_results:
            conversation.workflow_results = workflow_results
        
        conversation.updated_at = datetime.utcnow()
        await self.save_conversation(conversation)
        return True
    
    async def delete_conversation(self, chat_id: str) -> bool:
        """Delete conversation file."""
        filename = f"{chat_id}.json"
        filepath = self.conversations_dir / filename
        
        if filepath.exists():
            filepath.unlink()
            logger.info(f"Conversation deleted for chat_id: {chat_id}")
            return True
        return False
    
    async def list_conversations(self) -> list:
        """List all conversation files."""
        conversation_files = []
        for file_path in self.conversations_dir.glob("*.json"):
            conversation_files.append({
                "chat_id": file_path.stem,
                "filename": file_path.name,
                "size": file_path.stat().st_size,
                "modified": file_path.stat().st_mtime
            })
        return conversation_files
    
    async def get_conversations_count(self) -> int:
        """Get count of conversation files."""
        return len(list(self.conversations_dir.glob("*.json")))
    
    async def get_conversation(self, chat_id: str) -> Optional['Conversation']:
        """Get conversation by chat_id (alias for load_conversation)."""
        return await self.load_conversation(chat_id)


# Global storage instances
workflow_storage = WorkflowStorage()
conversation_storage = ConversationStorage()
