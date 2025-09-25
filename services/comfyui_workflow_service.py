"""ComfyUI Workflow Service for submitting workflow JSON directly to ComfyUI."""

import json
import logging
import aiohttp
from typing import Dict, Any, List, Optional
from config import settings

logger = logging.getLogger(__name__)


class ComfyUIWorkflowService:
    """Service for submitting workflow JSON directly to ComfyUI."""
    
    def __init__(self):
        self.api_url = settings.comfyui_api_url
        self.auth_token = settings.comfyui_auth_token
        self.api_key = settings.comfyui_api_key
    
    async def submit_workflow(self, workflow_data: Dict[str, Any], 
                            queue_number: int = 0, 
                            batch_count: int = 1, 
                            queue_node_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Submit workflow directly to ComfyUI using the new /api/workflow/fresh endpoint.
        
        Args:
            workflow_data: The workflow JSON data
            queue_number: Queue position (-1 for front, 0 for normal, >0 for specific position)
            batch_count: Number of batches
            queue_node_ids: Optional list of node IDs for partial execution
            
        Returns:
            API response data
        """
        try:
            # Clean up the workflow JSON (remove localized names)
            cleaned_workflow = self._cleanup_workflow_json(workflow_data.copy())
            
            # Add frontend version if not present
            if 'extra' not in cleaned_workflow:
                cleaned_workflow['extra'] = {}
            if 'frontendVersion' not in cleaned_workflow['extra']:
                cleaned_workflow['extra']['frontendVersion'] = settings.comfyui_frontend_version
            
            # Send directly to ComfyUI
            api_response = await self._send_workflow_to_comfyui(cleaned_workflow, queue_number, queue_node_ids)
            
            return {
                'success': True,
                'workflow': cleaned_workflow,
                'api_response': api_response,
                'message': 'Workflow submitted successfully'
            }
            
        except Exception as e:
            logger.error(f"Error submitting workflow: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to submit workflow'
            }
    
    def _cleanup_workflow_json(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Clean up workflow JSON by removing localized names."""
        if 'nodes' in workflow:
            for node in workflow['nodes']:
                # Remove localized_name from inputs
                if 'inputs' in node:
                    for slot in node['inputs']:
                        if 'localized_name' in slot:
                            del slot['localized_name']
                
                # Remove localized_name from outputs
                if 'outputs' in node:
                    for slot in node['outputs']:
                        if 'localized_name' in slot:
                            del slot['localized_name']
        
        return workflow
    
    async def _send_workflow_to_comfyui(self, workflow_data: Dict[str, Any], 
                                      queue_number: int = 0, 
                                      queue_node_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Send workflow JSON directly to ComfyUI using the new /api/workflow/fresh endpoint.
        
        Args:
            workflow_data: The cleaned workflow JSON data
            queue_number: Queue position (-1 for front, 0 for normal, >0 for specific position)
            queue_node_ids: Optional list of node IDs for partial execution
            
        Returns:
            Response from ComfyUI API
        """
        try:
            url = f"{self.api_url}/api/workflow/fresh"
            
            headers = {
                'Accept': '*/*',
                'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
                'Cache-Control': 'max-age=0',
                'Connection': 'keep-alive',
                'Content-Type': 'application/json',
                'Comfy-User': '',
                'Origin': self.api_url,
                'Referer': f'{self.api_url}/',
                'Sec-Fetch-Dest': 'empty',
                'Sec-Fetch-Mode': 'cors',
                'Sec-Fetch-Site': 'same-origin',
                'User-Agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Mobile Safari/537.36'
            }
            
            # Add optional parameters to workflow data
            if queue_node_ids:
                workflow_data['partial_execution_targets'] = queue_node_ids
            
            if queue_number == -1:
                workflow_data['front'] = True
            elif queue_number != 0:
                workflow_data['number'] = queue_number
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json=workflow_data,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    response_data = await response.json()
                    
                    if response.status == 200:
                        logger.info(f"Successfully submitted workflow to ComfyUI: {response_data}")
                        return {
                            'status': 'success',
                            'status_code': response.status,
                            'data': response_data
                        }
                    else:
                        logger.error(f"ComfyUI API error: {response.status} - {response_data}")
                        return {
                            'status': 'error',
                            'status_code': response.status,
                            'error': response_data
                        }
                        
        except aiohttp.ClientError as e:
            logger.error(f"HTTP client error: {e}")
            return {
                'status': 'error',
                'error': f"HTTP client error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Unexpected error sending to ComfyUI: {e}")
            return {
                'status': 'error',
                'error': f"Unexpected error: {str(e)}"
            }
    
    def get_workflow_summary(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get a summary of the workflow for debugging purposes."""
        try:
            nodes = workflow_data.get('nodes', [])
            links = workflow_data.get('links', [])
            
            node_types = {}
            for node in nodes:
                class_type = node.get('class_type', '') or node.get('type', 'Unknown')
                node_types[class_type] = node_types.get(class_type, 0) + 1
            
            return {
                'total_nodes': len(nodes),
                'total_links': len(links),
                'node_types': node_types,
                'has_extra': 'extra' in workflow_data,
                'frontend_version': workflow_data.get('extra', {}).get('frontendVersion', 'Not set')
            }
            
        except Exception as e:
            logger.error(f"Error getting workflow summary: {e}")
            return {'error': str(e)}
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """Get the current queue status from ComfyUI."""
        try:
            url = f"{self.api_url}/queue"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            'status': 'success',
                            'data': data
                        }
                    else:
                        return {
                            'status': 'error',
                            'status_code': response.status,
                            'error': 'Failed to get queue status'
                        }
                        
        except Exception as e:
            logger.error(f"Error getting queue status: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def get_history(self, prompt_id: str = None) -> Dict[str, Any]:
        """Get execution history from ComfyUI."""
        try:
            url = f"{self.api_url}/history"
            if prompt_id:
                url += f"/{prompt_id}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            'status': 'success',
                            'data': data
                        }
                    else:
                        return {
                            'status': 'error',
                            'status_code': response.status,
                            'error': 'Failed to get history'
                        }
                        
        except Exception as e:
            logger.error(f"Error getting history: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def download_image(self, filename: str, subfolder: str = "", image_type: str = "output") -> Dict[str, Any]:
        """Download an image from ComfyUI."""
        try:
            url = f"{self.api_url}/view"
            params = {
                'filename': filename,
                'type': image_type,
                'subfolder': subfolder
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=30)) as response:
                    if response.status == 200:
                        # Get the image data
                        image_data = await response.read()
                        content_type = response.headers.get('content-type', 'image/png')
                        
                        return {
                            'status': 'success',
                            'data': image_data,
                            'content_type': content_type,
                            'filename': filename,
                            'size': len(image_data)
                        }
                    else:
                        return {
                            'status': 'error',
                            'status_code': response.status,
                            'error': f'Failed to download image: {filename}'
                        }
                        
        except Exception as e:
            logger.error(f"Error downloading image {filename}: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def get_image_url(self, filename: str, subfolder: str = "", image_type: str = "output") -> str:
        """Get the URL for viewing/downloading an image from ComfyUI."""
        params = {
            'filename': filename,
            'type': image_type,
            'subfolder': subfolder
        }
        
        # Build query string
        query_string = "&".join([f"{k}={v}" for k, v in params.items() if v])
        return f"{self.api_url}/view?{query_string}"