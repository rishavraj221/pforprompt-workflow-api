"""Workflow modification service for updating ComfyUI workflows based on user queries."""

import json
import logging
from typing import Dict, Any, List, Optional
from copy import deepcopy

from services.llm_service import LLMService
from db.database import workflow_storage

logger = logging.getLogger(__name__)


class WorkflowModificationService:
    """Service for modifying ComfyUI workflows based on user queries."""
    
    def __init__(self):
        self.llm_service = LLMService()
    
    async def process_user_query(self, chat_id: str, user_query: str) -> Dict[str, Any]:
        """Process user query and determine if workflow modifications are needed."""
        try:
            # Load current workflow
            workflow_data = await workflow_storage.load_workflow(chat_id)
            if not workflow_data:
                return {
                    "success": False,
                    "error": "No workflow found for this chat session",
                    "requires_update": False
                }
            
            # Analyze if query requires workflow updates
            analysis = await self.llm_service.analyze_workflow_update_intent(user_query, workflow_data)
            
            if not analysis.get("requires_update", False):
                return {
                    "success": True,
                    "requires_update": False,
                    "reason": analysis.get("reason", "Query does not require workflow modifications"),
                    "confidence": analysis.get("confidence", 0.0)
                }
            
            # Generate modifications
            modifications = await self.llm_service.generate_workflow_modifications(
                user_query, workflow_data, analysis
            )
            
            if not modifications.get("success", False):
                return {
                    "success": False,
                    "error": modifications.get("error", "Failed to generate modifications"),
                    "requires_update": True,
                    "analysis": analysis
                }
            
            # Apply modifications to workflow
            modified_workflow = await self._apply_modifications(workflow_data, modifications)
            
            if not modified_workflow:
                return {
                    "success": False,
                    "error": "Failed to apply modifications to workflow",
                    "requires_update": True,
                    "analysis": analysis,
                    "modifications": modifications
                }
            
            # Save modified workflow
            save_result = await self._save_modified_workflow(chat_id, modified_workflow)
            
            return {
                "success": True,
                "requires_update": True,
                "reason": analysis.get("reason", "Workflow updated based on user query"),
                "confidence": analysis.get("confidence", 0.0),
                "modifications": modifications.get("modifications", []),
                "workflow_updated": save_result,
                "analysis": analysis
            }
            
        except Exception as e:
            logger.error(f"Error processing user query for workflow modification: {e}")
            return {
                "success": False,
                "error": str(e),
                "requires_update": False
            }
    
    async def _apply_modifications(self, workflow_data: Dict[str, Any], modifications: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Apply modifications to workflow data."""
        try:
            # Create a deep copy to avoid modifying the original
            modified_workflow = deepcopy(workflow_data)
            
            # Get the list of modifications to apply
            mods = modifications.get("modifications", [])
            
            for mod in mods:
                node_id = mod.get("node_id")
                parameter_path = mod.get("parameter_path")
                new_value = mod.get("new_value")
                
                if not all([node_id, parameter_path, new_value is not None]):
                    logger.warning(f"Skipping invalid modification: {mod}")
                    continue
                
                # Find the node in the workflow
                node = self._find_node_by_id(modified_workflow, node_id)
                if not node:
                    logger.warning(f"Node {node_id} not found in workflow")
                    continue
                
                # Apply the modification
                success = self._apply_node_modification(node, parameter_path, new_value)
                if not success:
                    logger.warning(f"Failed to apply modification to node {node_id}: {parameter_path} = {new_value}")
            
            # Validate the modified workflow
            if self._validate_workflow(modified_workflow):
                return modified_workflow
            else:
                logger.error("Modified workflow failed validation")
                return None
                
        except Exception as e:
            logger.error(f"Error applying modifications: {e}")
            return None
    
    def _find_node_by_id(self, workflow_data: Dict[str, Any], node_id: int) -> Optional[Dict[str, Any]]:
        """Find a node by its ID in the workflow."""
        try:
            nodes = workflow_data.get("nodes", [])
            for node in nodes:
                if node.get("id") == node_id:
                    return node
            return None
        except Exception as e:
            logger.error(f"Error finding node {node_id}: {e}")
            return None
    
    def _apply_node_modification(self, node: Dict[str, Any], parameter_path: str, new_value: Any) -> bool:
        """Apply a modification to a specific node parameter."""
        try:
            # Handle different parameter path formats
            if parameter_path.startswith("widgets_values["):
                # Extract array index
                import re
                match = re.search(r'widgets_values\[(\d+)\]', parameter_path)
                if match:
                    index = int(match.group(1))
                    if "widgets_values" not in node:
                        node["widgets_values"] = []
                    
                    # Ensure the array is large enough
                    while len(node["widgets_values"]) <= index:
                        node["widgets_values"].append(None)
                    
                    # Apply the modification
                    node["widgets_values"][index] = new_value
                    return True
            
            elif parameter_path.startswith("inputs."):
                # Handle input parameters
                param_name = parameter_path[7:]  # Remove "inputs." prefix
                if "inputs" not in node:
                    node["inputs"] = {}
                node["inputs"][param_name] = new_value
                return True
            
            else:
                # Direct property modification
                node[parameter_path] = new_value
                return True
                
        except Exception as e:
            logger.error(f"Error applying node modification: {e}")
            return False
    
    def _validate_workflow(self, workflow_data: Dict[str, Any]) -> bool:
        """Basic validation of workflow structure."""
        try:
            # Check required fields
            required_fields = ["nodes", "links"]
            for field in required_fields:
                if field not in workflow_data:
                    logger.error(f"Missing required field: {field}")
                    return False
            
            # Check nodes structure
            nodes = workflow_data.get("nodes", [])
            if not isinstance(nodes, list):
                logger.error("Nodes must be a list")
                return False
            
            # Check that all nodes have required fields
            for node in nodes:
                if not isinstance(node, dict):
                    logger.error("Each node must be a dictionary")
                    return False
                
                if "id" not in node or "type" not in node:
                    logger.error("Each node must have 'id' and 'type' fields")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating workflow: {e}")
            return False
    
    async def _save_modified_workflow(self, chat_id: str, modified_workflow: Dict[str, Any]) -> bool:
        """Save the modified workflow."""
        try:
            # Save to file system
            await workflow_storage.save_workflow(chat_id, modified_workflow)
            
            # Log the modification
            logger.info(f"Workflow modified and saved for chat_id: {chat_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error saving modified workflow: {e}")
            return False
    
    async def get_modification_history(self, chat_id: str) -> List[Dict[str, Any]]:
        """Get history of workflow modifications for a chat session."""
        try:
            # This could be extended to track modification history
            # For now, return empty list
            return []
        except Exception as e:
            logger.error(f"Error getting modification history: {e}")
            return []
    
    def get_common_modifications(self) -> Dict[str, Any]:
        """Get information about common workflow modifications."""
        return {
            "batch_size": {
                "description": "Number of images to generate in one batch",
                "node_type": "EmptyLatentImage",
                "parameter": "batch_size",
                "parameter_path": "widgets_values[2]"
            },
            "image_width": {
                "description": "Width of generated images",
                "node_type": "EmptyLatentImage", 
                "parameter": "width",
                "parameter_path": "widgets_values[0]"
            },
            "image_height": {
                "description": "Height of generated images",
                "node_type": "EmptyLatentImage",
                "parameter": "height", 
                "parameter_path": "widgets_values[1]"
            },
            "positive_prompt": {
                "description": "Positive text prompt for image generation",
                "node_type": "CLIPTextEncode",
                "parameter": "text",
                "parameter_path": "widgets_values[0]"
            },
            "negative_prompt": {
                "description": "Negative text prompt for image generation",
                "node_type": "CLIPTextEncode",
                "parameter": "text", 
                "parameter_path": "widgets_values[0]"
            },
            "sampling_steps": {
                "description": "Number of sampling steps",
                "node_type": "KSampler",
                "parameter": "steps",
                "parameter_path": "widgets_values[2]"
            },
            "cfg_scale": {
                "description": "CFG scale for guidance",
                "node_type": "KSampler",
                "parameter": "cfg",
                "parameter_path": "widgets_values[3]"
            }
        }
