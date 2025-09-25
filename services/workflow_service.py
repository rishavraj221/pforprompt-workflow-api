"""Workflow service for ComfyUI workflow management."""

from typing import Dict, Any, Optional
from datetime import datetime

from db.models import WorkflowUploadRequest, WorkflowUploadResponse, WorkflowAnalysis
from db.database import workflow_storage
from services.llm_service import LLMService


class WorkflowService:
    """Service class for ComfyUI workflow business logic."""
    
    def __init__(self):
        self.llm_service = LLMService()
    
    async def upload_workflow(self, request: WorkflowUploadRequest) -> WorkflowUploadResponse:
        """Upload and save a ComfyUI workflow."""
        try:
            # Save workflow to file
            filepath = await workflow_storage.save_workflow(
                request.chat_id, 
                request.workflow_data
            )
            
            return WorkflowUploadResponse(
                success=True,
                message="Workflow uploaded successfully",
                chat_id=request.chat_id,
                workflow_file=filepath
            )
            
        except Exception as e:
            return WorkflowUploadResponse(
                success=False,
                message=f"Failed to upload workflow: {str(e)}",
                chat_id=request.chat_id,
                workflow_file=""
            )
    
    async def analyze_workflow(self, chat_id: str) -> Optional[WorkflowAnalysis]:
        """Analyze a workflow and return structured analysis."""
        try:
            # Load workflow data
            workflow_data = await workflow_storage.load_workflow(chat_id)
            if not workflow_data:
                return None
            
            # Analyze using LLM
            analysis_data = await self.llm_service.analyze_workflow(workflow_data)
            
            # Create structured analysis
            analysis = WorkflowAnalysis(
                chat_id=chat_id,
                workflow_summary=analysis_data.get("workflow_summary", "Analysis failed"),
                inputs=analysis_data.get("inputs", []),
                workflow_type=analysis_data.get("workflow_type", "Unknown"),
                complexity_level=analysis_data.get("complexity_level", "Unknown"),
                estimated_time=analysis_data.get("estimated_time")
            )
            
            return analysis
            
        except Exception as e:
            # Return error analysis
            return WorkflowAnalysis(
                chat_id=chat_id,
                workflow_summary=f"Error analyzing workflow: {str(e)}",
                inputs=[],
                workflow_type="Error",
                complexity_level="Unknown",
                estimated_time=None
            )
    
    async def get_workflow(self, chat_id: str) -> Optional[Dict[str, Any]]:
        """Get workflow data by chat_id."""
        return await workflow_storage.load_workflow(chat_id)
    
    async def delete_workflow(self, chat_id: str) -> bool:
        """Delete workflow by chat_id."""
        return await workflow_storage.delete_workflow(chat_id)
    
    async def list_workflows(self) -> list:
        """List all workflows."""
        return await workflow_storage.list_workflows()
    
    async def get_workflows_count(self) -> int:
        """Get count of workflows."""
        return await workflow_storage.get_workflows_count()
    
    def extract_workflow_inputs(self, workflow_data: Dict[str, Any]) -> list:
        """Extract input requirements from workflow data."""
        inputs = []
        
        try:
            nodes = workflow_data.get("nodes", [])
            
            for node in nodes:
                # Look for input nodes
                if node.get("class_type") in ["LoadImage", "LoadText", "LoadNumber", "LoadFloat"]:
                    input_info = {
                        "name": node.get("title", node.get("class_type")),
                        "required": True,
                        "description": f"Input from {node.get('class_type')} node",
                        "default_value": None,
                        "constraints": {}
                    }
                    inputs.append(input_info)
                
                # Look for nodes with input parameters
                elif "inputs" in node:
                    for input_key, input_value in node["inputs"].items():
                        if isinstance(input_value, (str, int, float)) and not input_key.startswith("_"):
                            input_info = {
                                "name": f"{node.get('title', node.get('class_type'))} - {input_key}",
                                "required": False,
                                "description": f"Parameter {input_key} for {node.get('class_type')}",
                                "default_value": input_value,
                                "constraints": {}
                            }
                            inputs.append(input_info)
            
            return inputs
            
        except Exception as e:
            return []
    
