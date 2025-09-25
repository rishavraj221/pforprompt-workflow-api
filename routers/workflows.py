"""ComfyUI workflow management routes."""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any

from db.models import WorkflowUploadRequest, WorkflowUploadResponse, WorkflowAnalysis
from services.workflow_service import WorkflowService
from services.comfyui_workflow_service import ComfyUIWorkflowService
from websocket_manager import manager

router = APIRouter(prefix="/workflows", tags=["workflows"])

# Initialize services
workflow_service = WorkflowService()
workflow_service_comfy = ComfyUIWorkflowService()


@router.post("/upload", response_model=WorkflowUploadResponse)
async def upload_workflow(request: WorkflowUploadRequest):
    """Upload a ComfyUI workflow JSON."""
    # Upload the workflow
    response = await workflow_service.upload_workflow(request)
    
    return response


@router.get("/{chat_id}")
async def get_workflow(chat_id: str):
    """Get workflow data by chat_id."""
    workflow = await workflow_service.get_workflow(chat_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    return {"chat_id": chat_id, "workflow": workflow}


@router.delete("/{chat_id}")
async def delete_workflow(chat_id: str):
    """Delete workflow by chat_id."""
    success = await workflow_service.delete_workflow(chat_id)
    if not success:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    return {"message": "Workflow deleted successfully"}


@router.get("/")
async def list_workflows():
    """List all workflows."""
    workflows = await workflow_service.list_workflows()
    return {"workflows": workflows, "count": len(workflows)}


@router.post("/{chat_id}/convert")
async def convert_workflow_to_api(chat_id: str, queue_number: int = 0, queue_node_ids: list = None):
    """Convert a workflow to ComfyUI API payload format."""
    try:
        # Get the workflow data
        workflow_data = await workflow_service.get_workflow(chat_id)
        if not workflow_data:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        # Convert to API payload
        result = await workflow_service_comfy.submit_workflow(
            workflow_data=workflow_data,
            queue_number=queue_number,
            queue_node_ids=queue_node_ids
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Conversion failed: {str(e)}")


@router.post("/convert")
async def convert_workflow_direct(workflow_data: Dict[str, Any], queue_number: int = 0, queue_node_ids: list = None):
    """Convert a workflow JSON directly to ComfyUI API payload format."""
    try:
        # Convert to API payload
        result = await workflow_service_comfy.submit_workflow(
            workflow_data=workflow_data,
            queue_number=queue_number,
            queue_node_ids=queue_node_ids
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Conversion failed: {str(e)}")


@router.get("/{chat_id}/summary")
async def get_workflow_summary(chat_id: str):
    """Get a summary of the workflow for debugging purposes."""
    try:
        # Get the workflow data
        workflow_data = await workflow_service.get_workflow(chat_id)
        if not workflow_data:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        # Get summary
        summary = workflow_service_comfy.get_workflow_summary(workflow_data)
        
        return {
            "chat_id": chat_id,
            "summary": summary
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get summary: {str(e)}")


@router.get("/comfyui/queue")
async def get_comfyui_queue_status():
    """Get the current ComfyUI queue status."""
    try:
        result = await workflow_service_comfy.get_queue_status()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get queue status: {str(e)}")


@router.get("/comfyui/history")
async def get_comfyui_history(prompt_id: str = None):
    """Get ComfyUI execution history."""
    try:
        result = await workflow_service_comfy.get_history(prompt_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get history: {str(e)}")


