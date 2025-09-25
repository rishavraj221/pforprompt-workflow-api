"""Pydantic models for ComfyUI workflow backend."""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class MessageType(str, Enum):
    """WebSocket message types."""
    WORKFLOW_ANALYSIS = "workflow_analysis"
    CHAT_MESSAGE = "chat_message"
    ANALYZE_WORKFLOW = "analyze_workflow"
    WORKFLOW_EXECUTION = "workflow_execution"
    WORKFLOW_STATUS = "workflow_status"
    WORKFLOW_PROGRESS = "workflow_progress"
    WORKFLOW_COMPLETED = "workflow_completed"
    WORKFLOW_UPDATE_DETECTED = "workflow_update_detected"
    WORKFLOW_UPDATE_ANALYSIS = "workflow_update_analysis"
    WORKFLOW_UPDATE_PROGRESS = "workflow_update_progress"
    WORKFLOW_UPDATE_COMPLETED = "workflow_update_completed"
    WORKFLOW_UPDATE_FAILED = "workflow_update_failed"
    ERROR = "error"
    SUCCESS = "success"


class WorkflowUploadRequest(BaseModel):
    """Request model for workflow upload."""
    chat_id: str = Field(..., min_length=1, max_length=100)
    workflow_data: Dict[str, Any] = Field(..., description="ComfyUI workflow JSON data")


class WorkflowUploadResponse(BaseModel):
    """Response model for workflow upload."""
    success: bool
    message: str
    chat_id: str
    workflow_file: str


class WorkflowAnalysis(BaseModel):
    """Model for workflow analysis results."""
    chat_id: str
    workflow_summary: str = Field(..., description="LLM-generated summary of what the workflow does")
    inputs: List[Dict[str, Any]] = Field(..., description="List of inputs for the workflow")
    workflow_type: str = Field(..., description="Type/category of the workflow")
    complexity_level: str = Field(..., description="Simple/Medium/Complex")
    estimated_time: Optional[str] = Field(None, description="Estimated execution time")


class WebSocketMessage(BaseModel):
    """WebSocket message model."""
    type: MessageType
    chat_id: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatMessage(BaseModel):
    """Chat message model."""
    chat_id: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    sender: str = "user"  # user or assistant


class WorkflowInput(BaseModel):
    """Model for workflow input requirements."""
    name: str = Field(..., description="Input parameter name")
    required: bool = Field(default=True)
    description: str = Field(..., description="Description of what this input does")
    default_value: Optional[Any] = Field(None, description="Default value if any")
    constraints: Optional[Dict[str, Any]] = Field(None, description="Input constraints")


class ConversationMessage(BaseModel):
    """Individual message in a conversation."""
    message: str
    sender: str  # "user" or "assistant"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    message_type: str = "chat_message"  # "chat_message", "workflow_analysis", "workflow_inputs", etc.


class Conversation(BaseModel):
    """Complete conversation model."""
    chat_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    messages: List[ConversationMessage] = Field(default_factory=list)
    workflow_analysis: Optional[Dict[str, Any]] = None
    workflow_inputs: Optional[Dict[str, Any]] = None
    workflow_results: Optional[Dict[str, Any]] = None


class ConversationResponse(BaseModel):
    """Response model for conversation data."""
    chat_id: str
    created_at: datetime
    updated_at: datetime
    message_count: int
    last_message: Optional[ConversationMessage] = None


class WorkflowModification(BaseModel):
    """Model for individual workflow modification."""
    node_id: int = Field(..., description="ID of the node to modify")
    parameter_path: str = Field(..., description="Path to the parameter (e.g., 'widgets_values[0]')")
    old_value: Any = Field(..., description="Previous value of the parameter")
    new_value: Any = Field(..., description="New value for the parameter")
    description: str = Field(..., description="Description of what this change does")


class WorkflowUpdateAnalysis(BaseModel):
    """Model for workflow update analysis results."""
    requires_update: bool = Field(..., description="Whether the query requires workflow updates")
    reason: str = Field(..., description="Explanation of why update is/isn't needed")
    modifications: List[WorkflowModification] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence level of the analysis")


class WorkflowUpdateResult(BaseModel):
    """Model for workflow update results."""
    success: bool = Field(..., description="Whether the update was successful")
    modifications_applied: List[WorkflowModification] = Field(default_factory=list)
    workflow_updated: bool = Field(..., description="Whether the workflow file was updated")
    error_message: Optional[str] = Field(None, description="Error message if update failed")


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    workflows_count: int = 0
    conversations_count: int = 0
