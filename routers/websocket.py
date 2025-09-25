"""WebSocket routes for real-time chat communication."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
import logging

from websocket_manager import manager
from services.llm_service import LLMService
from services.conversation_service import ConversationService
from services.workflow_service import WorkflowService
from db.models import WebSocketMessage, MessageType

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize services
llm_service = LLMService()
conversation_service = ConversationService()
workflow_service = WorkflowService()


@router.websocket("/ws/{chat_id}")
async def websocket_endpoint(websocket: WebSocket, chat_id: str):
    """WebSocket endpoint for chat communication."""
    await manager.connect(websocket, chat_id)
    
    try:
        # Send welcome message
        await manager.send_success(chat_id, f"Connected to chat session: {chat_id}")
        
        # Send previous conversation history if it exists
        await send_conversation_history(chat_id)
        
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                # Parse the message
                import json
                message_data = json.loads(data)
                message_type = message_data.get("type", "")
                message_text = message_data.get("message", "")
                
                # Handle different message types
                if message_type == "analyze_workflow":
                    await handle_analyze_workflow_request(chat_id)
                elif message_type == "run_workflow" or message_type == "execute_workflow":
                    await handle_run_workflow_request(chat_id, message_data)
                elif message_type == "workflow_status":
                    await handle_workflow_status_request(chat_id)
                elif message_text:
                    # Check if the message contains workflow execution keywords
                    if await is_workflow_execution_request(message_text):
                        await handle_run_workflow_request(chat_id, {"message": message_text})
                    else:
                        # Send user message back to confirm receipt
                        # await manager.send_chat_message(chat_id, message_text, "user")
                        
                        # Process potential workflow update request
                        await manager.process_workflow_update_request(chat_id, message_text)
                
            except json.JSONDecodeError:
                # Handle plain text messages
                # Check if the message is requesting workflow execution
                if await is_workflow_execution_request(data):
                    await handle_run_workflow_request(chat_id, {"message": data})
                else:
                    # Process potential workflow update request
                    await manager.process_workflow_update_request(chat_id, data)
                
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                await manager.send_error(chat_id, f"Error processing message: {str(e)}")
    
    except WebSocketDisconnect:
        manager.disconnect(websocket, chat_id)
        logger.info(f"WebSocket disconnected for chat_id: {chat_id}")
    except Exception as e:
        logger.error(f"WebSocket error for chat_id {chat_id}: {e}")
        manager.disconnect(websocket, chat_id)


async def handle_analyze_workflow_request(chat_id: str):
    """Handle workflow analysis request from frontend."""
    try:
        # Check if workflow exists for this chat_id
        workflow_data = await workflow_service.get_workflow(chat_id)
        if not workflow_data:
            await manager.send_error(chat_id, "No workflow found for this chat session")
            return
        
        # Send analysis started message
        await manager.send_success(chat_id, "Starting workflow analysis...")
        
        # Analyze the workflow
        analysis = await workflow_service.analyze_workflow(chat_id)
        
        if analysis:
            # Send workflow analysis via WebSocket (includes inputs)
            await manager.send_workflow_analysis(chat_id, analysis.dict())
            
            # Send success message
            await manager.send_success(chat_id, "Workflow analysis completed!")
        else:
            await manager.send_error(chat_id, "Failed to analyze workflow")
            
    except Exception as e:
        logger.error(f"Error analyzing workflow for {chat_id}: {e}")
        await manager.send_error(chat_id, f"Error during workflow analysis: {str(e)}")


async def send_conversation_history(chat_id: str):
    """Send previous conversation history to the connected client."""
    try:
        # Get conversation history
        conversation = await conversation_service.get_conversation(chat_id)
        
        if conversation and conversation.messages:
            # Send conversation history message
            await manager.send_success(chat_id, f"Loading {len(conversation.messages)} previous messages...")
            
            # Send each previous message
            for message in conversation.messages:
                # Create WebSocket message for each historical message
                ws_message = WebSocketMessage(
                    type=MessageType.CHAT_MESSAGE,
                    chat_id=chat_id,
                    data={
                        "message": message.message,
                        "sender": message.sender,
                        "timestamp": str(message.timestamp),
                        "is_history": True  # Flag to indicate this is historical data
                    }
                )
                
                await manager.send_to_chat(ws_message, chat_id)
            
            # Send workflow analysis if available (includes inputs)
            if conversation.workflow_analysis:
                await manager.send_workflow_analysis(chat_id, conversation.workflow_analysis)
            
            await manager.send_success(chat_id, "Conversation history loaded successfully!")
        else:
            await manager.send_success(chat_id, "Starting new conversation...")
            
            # Check if there's a workflow for this chat_id but no conversation history
            # If so, send a message to the frontend to trigger workflow analysis
            workflow_data = await workflow_service.get_workflow(chat_id)
            if workflow_data:
                await manager.send_success(chat_id, "Workflow detected! Send 'analyze_workflow' to analyze it or 'run the workflow' to execute it.")
            
    except Exception as e:
        logger.error(f"Error sending conversation history for {chat_id}: {e}")
        await manager.send_error(chat_id, f"Error loading conversation history: {str(e)}")


async def is_workflow_execution_request(message_text: str) -> bool:
    """Check if the message is requesting workflow execution."""
    execution_keywords = [
        "run the workflow",
        "execute workflow", 
        "start workflow",
        "run workflow",
        "execute the workflow",
        "run it",
        "execute it",
        "start it",
        "go ahead",
        "let's run",
        "let's execute",
        "run now",
        "execute now"
    ]
    
    message_lower = message_text.lower().strip()
    return any(keyword in message_lower for keyword in execution_keywords)


async def handle_run_workflow_request(chat_id: str, message_data: dict):
    """Handle workflow execution request from frontend."""
    try:
        # Check if workflow exists for this chat_id
        workflow_data = await workflow_service.get_workflow(chat_id)
        if not workflow_data:
            await manager.send_error(chat_id, "No workflow found for this chat session. Please upload a workflow first.")
            return
        
        # Check if there's already a workflow running
        current_status = manager.get_workflow_status(chat_id)
        if current_status.get("status") in ["starting", "submitted", "running"]:
            await manager.send_error(chat_id, "A workflow is already running for this chat session. Please wait for it to complete.")
            return
        
        # Get queue number from message data (default to 0)
        queue_number = message_data.get("queue_number", 0)
        
        # Send confirmation message
        await manager.send_success(chat_id, "Starting workflow execution...")
        
        # Execute the workflow
        await manager.execute_workflow(chat_id, workflow_data, queue_number)
        
    except Exception as e:
        logger.error(f"Error running workflow for {chat_id}: {e}")
        await manager.send_error(chat_id, f"Error during workflow execution: {str(e)}")


async def handle_workflow_status_request(chat_id: str):
    """Handle workflow status request from frontend."""
    try:
        # Get current workflow status
        status = manager.get_workflow_status(chat_id)
        
        if status.get("status") == "not_running":
            await manager.send_success(chat_id, "No workflow is currently running for this chat session.")
        else:
            await manager.send_workflow_status(chat_id, status)
            
    except Exception as e:
        logger.error(f"Error getting workflow status for {chat_id}: {e}")
        await manager.send_error(chat_id, f"Error getting workflow status: {str(e)}")
