"""WebSocket connection manager for chat sessions."""

import json
import asyncio
from typing import Dict, Set, Any
from fastapi import WebSocket, WebSocketDisconnect
import logging

from db.models import WebSocketMessage, MessageType, ConversationMessage
from db.database import conversation_storage
from services.comfyui_workflow_service import ComfyUIWorkflowService
from services.workflow_modification_service import WorkflowModificationService

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for chat sessions."""
    
    def __init__(self):
        # Store active connections by chat_id
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # Initialize ComfyUI converter service
        self.workflow_service = ComfyUIWorkflowService()
        # Initialize workflow modification service
        self.modification_service = WorkflowModificationService()
        # Store running workflows by chat_id
        self.running_workflows: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, chat_id: str):
        """Accept a WebSocket connection for a specific chat_id."""
        await websocket.accept()
        
        if chat_id not in self.active_connections:
            self.active_connections[chat_id] = set()
        
        self.active_connections[chat_id].add(websocket)
        logger.info(f"WebSocket connected for chat_id: {chat_id}")
    
    def disconnect(self, websocket: WebSocket, chat_id: str):
        """Remove a WebSocket connection."""
        if chat_id in self.active_connections:
            self.active_connections[chat_id].discard(websocket)
            
            # Clean up empty chat_id entries
            if not self.active_connections[chat_id]:
                del self.active_connections[chat_id]
        
        logger.info(f"WebSocket disconnected for chat_id: {chat_id}")
    
    async def send_personal_message(self, message: WebSocketMessage, websocket: WebSocket):
        """Send a message to a specific WebSocket connection."""
        try:
            await websocket.send_text(message.json())
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
    
    async def send_to_chat(self, message: WebSocketMessage, chat_id: str):
        """Send a message to all connections in a chat session."""
        if chat_id not in self.active_connections:
            logger.warning(f"No active connections for chat_id: {chat_id}")
            return
        
        # Create a copy of the set to avoid modification during iteration
        connections = self.active_connections[chat_id].copy()
        
        for websocket in connections:
            try:
                await websocket.send_text(message.json())
            except Exception as e:
                logger.error(f"Error sending message to chat {chat_id}: {e}")
                # Remove the failed connection
                self.active_connections[chat_id].discard(websocket)
    
    async def send_workflow_analysis(self, chat_id: str, analysis_data: dict):
        """Send workflow analysis to chat."""
        # Save workflow analysis to conversation
        await conversation_storage.update_workflow_data(chat_id, workflow_analysis=analysis_data)
        
        # Send via WebSocket
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_ANALYSIS,
            chat_id=chat_id,
            data=analysis_data
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_chat_message(self, chat_id: str, message_text: str, sender: str = "assistant"):
        """Send a chat message to the chat session."""
        # Save message to conversation storage
        conversation_message = ConversationMessage(
            message=message_text,
            sender=sender,
            message_type="chat_message"
        )
        await conversation_storage.add_message(chat_id, conversation_message)
        
        # Send via WebSocket
        message = WebSocketMessage(
            type=MessageType.CHAT_MESSAGE,
            chat_id=chat_id,
            data={
                "message": message_text,
                "sender": sender,
                "timestamp": str(conversation_message.timestamp)
            }
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_error(self, chat_id: str, error_message: str):
        """Send an error message to the chat session."""
        message = WebSocketMessage(
            type=MessageType.ERROR,
            chat_id=chat_id,
            data={"error": error_message}
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_success(self, chat_id: str, success_message: str):
        """Send a success message to the chat session."""
        message = WebSocketMessage(
            type=MessageType.SUCCESS,
            chat_id=chat_id,
            data={"message": success_message}
        )
        await self.send_to_chat(message, chat_id)
    
    def get_connection_count(self, chat_id: str) -> int:
        """Get the number of active connections for a chat_id."""
        return len(self.active_connections.get(chat_id, set()))
    
    def get_all_chat_ids(self) -> Set[str]:
        """Get all active chat IDs."""
        return set(self.active_connections.keys())
    
    async def send_workflow_execution_started(self, chat_id: str, execution_data: Dict[str, Any]):
        """Send workflow execution started message."""
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_EXECUTION,
            chat_id=chat_id,
            data={
                "status": "started",
                "execution_id": execution_data.get("execution_id"),
                "message": "Workflow execution started",
                **execution_data
            }
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_workflow_status(self, chat_id: str, status_data: Dict[str, Any]):
        """Send workflow status update."""
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_STATUS,
            chat_id=chat_id,
            data=status_data
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_workflow_progress(self, chat_id: str, progress_data: Dict[str, Any]):
        """Send workflow progress update."""
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_PROGRESS,
            chat_id=chat_id,
            data=progress_data
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_workflow_completed(self, chat_id: str, completion_data: Dict[str, Any]):
        """Send workflow completion message."""
        # Save workflow results to conversation
        await conversation_storage.update_workflow_data(chat_id, workflow_results=completion_data)
        
        # Send via WebSocket
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_COMPLETED,
            chat_id=chat_id,
            data=completion_data
        )
        await self.send_to_chat(message, chat_id)
        
        # Also send a chat message with the results
        if completion_data.get("images"):
            image_count = len(completion_data["images"])
            result_message = f"Workflow completed successfully! Generated {image_count} image(s)."
            
            # Add image URLs to the message
            for i, image in enumerate(completion_data["images"], 1):
                result_message += f"\n\nImage {i}: {image['download_url']}"
        else:
            result_message = "Workflow completed successfully!"
        
        await self.send_chat_message(chat_id, result_message, "assistant")
    
    async def execute_workflow(self, chat_id: str, workflow_data: Dict[str, Any], queue_number: int = 0):
        """Execute a workflow and monitor its progress."""
        try:
            # Store workflow execution info
            execution_id = f"exec_{chat_id}_{asyncio.get_event_loop().time()}"
            self.running_workflows[chat_id] = {
                "execution_id": execution_id,
                "status": "starting",
                "start_time": asyncio.get_event_loop().time()
            }
            
            # Send execution started message
            await self.send_workflow_execution_started(chat_id, {
                "execution_id": execution_id,
                "queue_number": queue_number
            })
            
            # Convert and submit workflow
            result = await self.workflow_service.submit_workflow(
                workflow_data=workflow_data,
                queue_number=queue_number
            )
            
            if result["success"]:
                # Update status
                self.running_workflows[chat_id]["status"] = "submitted"
                self.running_workflows[chat_id]["api_response"] = result["api_response"]
                
                # Send status update
                await self.send_workflow_status(chat_id, {
                    "execution_id": execution_id,
                    "status": "submitted",
                    "message": "Workflow submitted to ComfyUI successfully",
                    "api_response": result["api_response"]
                })
                
                # Start monitoring the workflow
                asyncio.create_task(self._monitor_workflow_progress(chat_id, execution_id))
                
            else:
                # Handle submission failure
                self.running_workflows[chat_id]["status"] = "failed"
                await self.send_error(chat_id, f"Failed to submit workflow: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            logger.error(f"Error executing workflow for {chat_id}: {e}")
            await self.send_error(chat_id, f"Error executing workflow: {str(e)}")
    
    async def _monitor_workflow_progress(self, chat_id: str, execution_id: str):
        """Monitor workflow execution progress."""
        try:
            # Get the prompt_id from the running workflow data
            prompt_id = None
            if chat_id in self.running_workflows:
                api_response = self.running_workflows[chat_id].get("api_response", {})
                if api_response and "data" in api_response:
                    prompt_id = api_response["data"].get("prompt_id")
            
            if not prompt_id:
                logger.error(f"No prompt_id found for execution {execution_id}")
                await self.send_error(chat_id, "No prompt_id found for workflow monitoring")
                return
            
            # Monitor for a reasonable amount of time (5 minutes)
            max_monitoring_time = 300  # 5 minutes
            start_time = asyncio.get_event_loop().time()
            
            while (asyncio.get_event_loop().time() - start_time) < max_monitoring_time:
                # Check specific prompt history using the prompt_id
                history_response = await self.workflow_service.get_history(prompt_id)
                
                if history_response["status"] == "success":
                    history_data = history_response["data"]
                    logger.debug(f"History response for {prompt_id}: {history_data}")
                    
                    # Check if our specific prompt is in the history
                    if prompt_id in history_data:
                        prompt_data = history_data[prompt_id]
                        
                        # Check if workflow is completed
                        status = prompt_data.get("status", {})
                        if status.get("completed", False):
                            # Workflow completed successfully
                            outputs = prompt_data.get("outputs", {})
                            
                            # Extract image information
                            images = []
                            for node_id, node_output in outputs.items():
                                if "images" in node_output:
                                    for image_info in node_output["images"]:
                                        images.append({
                                            "node_id": node_id,
                                            "filename": image_info.get("filename"),
                                            "subfolder": image_info.get("subfolder", ""),
                                            "type": image_info.get("type", "output"),
                                            "download_url": self.workflow_service.get_image_url(
                                                filename=image_info.get("filename"),
                                                subfolder=image_info.get("subfolder", ""),
                                                image_type=image_info.get("type", "output")
                                            )
                                        })
                            
                            # Send completion message with results
                            await self.send_workflow_completed(chat_id, {
                                "execution_id": execution_id,
                                "prompt_id": prompt_id,
                                "status": "completed",
                                "message": "Workflow execution completed successfully",
                                "images": images,
                                "outputs": outputs,
                                "status_info": status
                            })
                            
                            # Clean up
                            if chat_id in self.running_workflows:
                                del self.running_workflows[chat_id]
                            return
                        else:
                            # Workflow is still running, check for errors
                            if status.get("status_str") == "error":
                                error_messages = status.get("messages", [])
                                error_text = "; ".join(error_messages) if error_messages else "Unknown error"
                                
                                # Send error status
                                await self.send_workflow_status(chat_id, {
                                    "execution_id": execution_id,
                                    "prompt_id": prompt_id,
                                    "status": "error",
                                    "message": f"Workflow execution failed: {error_text}",
                                    "error_details": error_messages
                                })
                                
                                # Send error message
                                await self.send_error(chat_id, f"Workflow execution failed: {error_text}")
                                
                                # Clean up
                                if chat_id in self.running_workflows:
                                    del self.running_workflows[chat_id]
                                return
                            else:
                                # Workflow is still running, send progress update
                                await self.send_workflow_progress(chat_id, {
                                    "execution_id": execution_id,
                                    "prompt_id": prompt_id,
                                    "status": "running",
                                    "message": "Workflow is executing...",
                                    "status_info": status
                                })
                    elif history_data == {}:
                        # Empty history response means workflow is still running but not yet in history
                        # This is normal - ComfyUI returns {} for running workflows
                        await self.send_workflow_progress(chat_id, {
                            "execution_id": execution_id,
                            "prompt_id": prompt_id,
                            "status": "running",
                            "message": "Workflow is executing... (not yet in history)"
                        })
                    else:
                        # Prompt not found in history, check queue status
                        queue_status = await self.workflow_service.get_queue_status()
                        if queue_status["status"] == "success":
                            queue_data = queue_status["data"]
                            
                            # Check if our workflow is still in queue
                            queue_pending = queue_data.get("queue_pending", [])
                            queue_running = queue_data.get("queue_running", [])
                            
                            # Look for our prompt_id in the queue
                            found_in_queue = False
                            for item in queue_pending + queue_running:
                                if isinstance(item, dict) and item.get("prompt_id") == prompt_id:
                                    found_in_queue = True
                                    break
                            
                            if found_in_queue:
                                # Send progress update
                                await self.send_workflow_progress(chat_id, {
                                    "execution_id": execution_id,
                                    "prompt_id": prompt_id,
                                    "status": "running",
                                    "queue_pending": len(queue_pending),
                                    "queue_running": len(queue_running),
                                    "message": f"Workflow is running. Queue: {len(queue_pending)} pending, {len(queue_running)} running"
                                })
                            else:
                                # Not in queue and not in history - might be an issue
                                await self.send_workflow_progress(chat_id, {
                                    "execution_id": execution_id,
                                    "prompt_id": prompt_id,
                                    "status": "unknown",
                                    "message": "Workflow status unknown - not found in queue or history"
                                })
                        else:
                            # Queue status failed
                            await self.send_workflow_progress(chat_id, {
                                "execution_id": execution_id,
                                "prompt_id": prompt_id,
                                "status": "checking",
                                "message": "Checking workflow status..."
                            })
                else:
                    # History check failed
                    await self.send_workflow_progress(chat_id, {
                        "execution_id": execution_id,
                        "prompt_id": prompt_id,
                        "status": "checking",
                        "message": "Checking workflow status..."
                    })
                
                # Wait before next check
                await asyncio.sleep(3)  # Check every 3 seconds
            
            # Timeout reached
            await self.send_workflow_status(chat_id, {
                "execution_id": execution_id,
                "prompt_id": prompt_id,
                "status": "timeout",
                "message": "Workflow monitoring timed out. Check ComfyUI directly for status."
            })
            
            # Clean up
            if chat_id in self.running_workflows:
                del self.running_workflows[chat_id]
                
        except Exception as e:
            logger.error(f"Error monitoring workflow progress for {chat_id}: {e}")
            await self.send_error(chat_id, f"Error monitoring workflow: {str(e)}")
    
    def get_workflow_status(self, chat_id: str) -> Dict[str, Any]:
        """Get current workflow execution status for a chat."""
        return self.running_workflows.get(chat_id, {"status": "not_running"})
    
    async def get_workflow_results(self, chat_id: str) -> Dict[str, Any]:
        """Get workflow results for a chat from conversation storage."""
        try:
            conversation = await conversation_storage.get_conversation(chat_id)
            if conversation and conversation.workflow_analysis:
                return {
                    "workflow_analysis": conversation.workflow_analysis,
                    "workflow_results": getattr(conversation, 'workflow_results', None)
                }
            return {"error": "No workflow data found for this chat"}
        except Exception as e:
            logger.error(f"Error getting workflow results for {chat_id}: {e}")
            return {"error": str(e)}
    
    async def cancel_workflow(self, chat_id: str) -> Dict[str, Any]:
        """Cancel a running workflow."""
        try:
            if chat_id in self.running_workflows:
                workflow_info = self.running_workflows[chat_id]
                prompt_id = None
                
                # Get prompt_id from stored workflow info
                api_response = workflow_info.get("api_response", {})
                if api_response and "data" in api_response:
                    prompt_id = api_response["data"].get("prompt_id")
                
                if prompt_id:
                    # Try to cancel the workflow in ComfyUI
                    # Note: ComfyUI doesn't have a direct cancel API, but we can stop monitoring
                    await self.send_workflow_status(chat_id, {
                        "execution_id": workflow_info.get("execution_id"),
                        "prompt_id": prompt_id,
                        "status": "cancelled",
                        "message": "Workflow monitoring cancelled by user"
                    })
                
                # Clean up
                del self.running_workflows[chat_id]
                return {"success": True, "message": "Workflow monitoring cancelled"}
            else:
                return {"success": False, "message": "No running workflow found for this chat"}
                
        except Exception as e:
            logger.error(f"Error cancelling workflow for {chat_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def send_workflow_update_detected(self, chat_id: str, detection_data: Dict[str, Any]):
        """Send workflow update detection message."""
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_UPDATE_DETECTED,
            chat_id=chat_id,
            data={
                "message": "Detected that your query may require workflow modifications",
                "user_query": detection_data.get("user_query"),
                **detection_data
            }
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_workflow_update_analysis(self, chat_id: str, analysis_data: Dict[str, Any]):
        """Send workflow update analysis results."""
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_UPDATE_ANALYSIS,
            chat_id=chat_id,
            data={
                "message": "Analyzing workflow modifications needed...",
                **analysis_data
            }
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_workflow_update_progress(self, chat_id: str, progress_data: Dict[str, Any]):
        """Send workflow update progress."""
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_UPDATE_PROGRESS,
            chat_id=chat_id,
            data={
                "message": "Applying workflow modifications...",
                **progress_data
            }
        )
        await self.send_to_chat(message, chat_id)
    
    async def send_workflow_update_completed(self, chat_id: str, completion_data: Dict[str, Any]):
        """Send workflow update completion message."""
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_UPDATE_COMPLETED,
            chat_id=chat_id,
            data={
                "message": "Workflow modifications completed successfully",
                **completion_data
            }
        )
        await self.send_to_chat(message, chat_id)
        
        # Also send a chat message with the results
        modifications = completion_data.get("modifications_applied", [])
        if modifications:
            result_message = f"✅ Workflow updated successfully! Applied {len(modifications)} modification(s):\n\n"
            for i, mod in enumerate(modifications, 1):
                result_message += f"{i}. {mod.get('description', 'Parameter updated')}\n"
                result_message += f"   Node {mod.get('node_id')}: {mod.get('old_value')} → {mod.get('new_value')}\n\n"
        else:
            result_message = "✅ Workflow updated successfully!"
        
        await self.send_chat_message(chat_id, result_message, "assistant")
    
    async def send_workflow_update_failed(self, chat_id: str, error_data: Dict[str, Any]):
        """Send workflow update failure message."""
        message = WebSocketMessage(
            type=MessageType.WORKFLOW_UPDATE_FAILED,
            chat_id=chat_id,
            data={
                "message": "Workflow update failed",
                **error_data
            }
        )
        await self.send_to_chat(message, chat_id)
        
        # Also send a chat message with the error
        error_message = f"❌ Failed to update workflow: {error_data.get('error', 'Unknown error')}"
        await self.send_chat_message(chat_id, error_message, "assistant")
    
    async def process_workflow_update_request(self, chat_id: str, user_query: str):
        """Process a workflow update request from user query."""
        try:
            # Send detection message
            await self.send_workflow_update_detected(chat_id, {
                "user_query": user_query,
                "timestamp": asyncio.get_event_loop().time()
            })
            
            # Process the query for workflow modifications
            result = await self.modification_service.process_user_query(chat_id, user_query)
            
            if not result.get("success", False):
                await self.send_workflow_update_failed(chat_id, {
                    "error": result.get("error", "Unknown error"),
                    "user_query": user_query
                })
                return
            
            if not result.get("requires_update", False):
                # No update needed, send chat response
                response = await self.modification_service.llm_service.generate_chat_response(
                    user_query, f"Chat session: {chat_id}"
                )
                await self.send_chat_message(chat_id, response, "assistant")
                return
            
            # Send analysis results
            await self.send_workflow_update_analysis(chat_id, {
                "reason": result.get("reason"),
                "confidence": result.get("confidence", 0.0),
                "modifications_count": len(result.get("modifications", [])),
                "user_query": user_query
            })
            
            # Send progress update
            await self.send_workflow_update_progress(chat_id, {
                "stage": "applying_modifications",
                "modifications_count": len(result.get("modifications", [])),
                "user_query": user_query
            })
            
            # Send completion message
            await self.send_workflow_update_completed(chat_id, {
                "success": True,
                "modifications_applied": result.get("modifications", []),
                "workflow_updated": result.get("workflow_updated", False),
                "reason": result.get("reason"),
                "confidence": result.get("confidence", 0.0),
                "user_query": user_query
            })
            
        except Exception as e:
            logger.error(f"Error processing workflow update request for {chat_id}: {e}")
            await self.send_workflow_update_failed(chat_id, {
                "error": str(e),
                "user_query": user_query
            })


# Global connection manager instance
manager = ConnectionManager()
