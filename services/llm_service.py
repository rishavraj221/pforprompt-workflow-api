"""LLM service for OpenAI API integration."""

import openai
from typing import Dict, Any, List
from config import settings
import logging

logger = logging.getLogger(__name__)


class LLMService:
    """Service for OpenAI API interactions."""
    
    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
    
    async def analyze_workflow(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze ComfyUI workflow and return structured analysis."""
        try:
            import json
            
            prompt = f"""
            Analyze this ComfyUI workflow and provide a structured analysis:

            Please provide:
            1. A clear summary of what this workflow does
            2. The type/category of workflow (e.g., image generation, upscaling, inpainting, etc.)
            3. Complexity level (Simple/Medium/Complex)
            4. Required inputs with their types and descriptions
            5. Estimated execution time (if possible)

            Format your response as JSON with these keys:
            - workflow_summary: string
            - workflow_type: string
            - complexity_level: string
            - inputs: array of objects with name, required, description, default_value, constraints
            - estimated_time: string (optional)

            Workflow Data:
            {json.dumps(workflow_data, indent=2)}
            """
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert in ComfyUI workflows. Analyze the provided workflow and return structured JSON data."},
                    {"role": "user", "content": prompt}
                ]
            )
            
            # Parse the response
            analysis_text = response.choices[0].message.content
            logger.info(f"LLM analysis completed for workflow")
            
            # Try to extract JSON from the response
            import json
            import re
            
            # Look for JSON in the response
            json_match = re.search(r'\{.*\}', analysis_text, re.DOTALL)
            if json_match:
                analysis_data = json.loads(json_match.group())
            else:
                # Fallback: create structured response from text
                analysis_data = {
                    "workflow_summary": analysis_text,
                    "workflow_type": "Unknown",
                    "complexity_level": "Medium",
                    "inputs": [],
                    "estimated_time": "Unknown"
                }
            
            return analysis_data
            
        except Exception as e:
            logger.error(f"Error analyzing workflow: {e}")
            return {
                "workflow_summary": "Unable to analyze workflow due to an error.",
                "workflow_type": "Unknown",
                "complexity_level": "Unknown",
                "inputs": [],
                "estimated_time": "Unknown",
                "error": str(e)
            }
    
    def _extract_workflow_info(self, workflow_data: Dict[str, Any]) -> str:
        """Extract relevant information from workflow for analysis."""
        try:
            # Extract node information
            nodes = workflow_data.get("nodes", [])
            node_types = []
            node_titles = []
            
            for node in nodes:
                node_type = node.get("class_type", "Unknown")
                node_title = node.get("title", node_type)
                node_types.append(node_type)
                node_titles.append(node_title)
            
            # Extract connections
            links = workflow_data.get("links", [])
            
            # Create summary for LLM
            info = f"""
            Nodes ({len(nodes)} total):
            {', '.join(set(node_types))}
            
            Node Details:
            {', '.join(node_titles[:10])}  # Limit to first 10
            
            Connections: {len(links)} links
            """
            
            return info
            
        except Exception as e:
            logger.error(f"Error extracting workflow info: {e}")
            return "Workflow data extraction failed"
    
    async def generate_chat_response(self, message: str, context: str = "") -> str:
        """Generate a chat response using LLM."""
        try:
            prompt = f"""
            Context: {context}
            
            User message: {message}
            
            Please provide a helpful response about ComfyUI workflows or the current workflow being discussed.
            """
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant for ComfyUI workflows. Provide clear, helpful responses about workflow usage and troubleshooting."},
                    {"role": "user", "content": prompt}
                ]
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating chat response: {e}")
            return "I'm sorry, I encountered an error while processing your message. Please try again."
    
    async def analyze_workflow_update_intent(self, user_query: str, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze if user query requires workflow modifications and what changes to make."""
        try:
            import json
            
            # Extract workflow structure for analysis
            workflow_summary = self._extract_workflow_info(workflow_data)
            
            prompt = f"""
            Analyze this user query and determine if it requires modifications to the ComfyUI workflow.
            
            User Query: "{user_query}"
            
            Current Workflow Summary:
            {workflow_summary}
            
            Determine:
            1. Does this query require workflow modifications? (true/false)
            2. If yes, what specific changes need to be made?
            3. Which nodes and parameters should be updated?
            4. What are the new values?
            
            Common modifications include:
            - Batch size changes (EmptyLatentImage node, batch_size parameter)
            - Prompt changes (CLIPTextEncode nodes, positive/negative prompts)
            - Image dimensions (EmptyLatentImage node, width/height parameters)
            - Sampling parameters (KSampler node, steps, cfg, etc.)
            - Model changes (CheckpointLoaderSimple node, ckpt_name)
            
            Respond with JSON format:
            {{
                "requires_update": boolean,
                "reason": "explanation of why update is/isn't needed",
                "modifications": [
                    {{
                        "node_id": integer,
                        "node_type": "string",
                        "parameter": "string", 
                        "old_value": "current_value",
                        "new_value": "updated_value",
                        "reason": "why this change is needed"
                    }}
                ],
                "confidence": 0.0-1.0
            }}
            """
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert in ComfyUI workflows. Analyze user queries to determine if workflow modifications are needed and provide specific parameter updates."},
                    {"role": "user", "content": prompt}
                ]
            )
            
            analysis_text = response.choices[0].message.content
            logger.info(f"Workflow update analysis completed for query: {user_query[:50]}...")
            
            # Parse JSON response
            import re
            json_match = re.search(r'\{.*\}', analysis_text, re.DOTALL)
            if json_match:
                analysis_data = json.loads(json_match.group())
            else:
                # Fallback response
                analysis_data = {
                    "requires_update": False,
                    "reason": "Unable to parse analysis response",
                    "modifications": [],
                    "confidence": 0.0
                }
            
            return analysis_data
            
        except Exception as e:
            logger.error(f"Error analyzing workflow update intent: {e}")
            return {
                "requires_update": False,
                "reason": f"Analysis failed: {str(e)}",
                "modifications": [],
                "confidence": 0.0
            }
    
    async def generate_workflow_modifications(self, user_query: str, workflow_data: Dict[str, Any], modification_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Generate the actual workflow modifications based on analysis."""
        try:
            import json
            
            prompt = f"""
            Based on the analysis, generate the specific workflow modifications needed.
            
            User Query: "{user_query}"
            
            Modification Plan:
            {json.dumps(modification_plan, indent=2)}
            
            Current Workflow Data:
            {json.dumps(workflow_data, indent=2)}
            
            For each modification in the plan, find the corresponding node and parameter in the workflow,
            and provide the exact path and new value needed.
            
            Respond with JSON format:
            {{
                "success": boolean,
                "modifications": [
                    {{
                        "node_id": integer,
                        "parameter_path": "string (e.g., 'widgets_values[0]' or 'inputs.width')",
                        "old_value": "current_value",
                        "new_value": "updated_value",
                        "description": "what this change does"
                    }}
                ],
                "updated_workflow": {{...}} // The complete modified workflow JSON
            }}
            
            Important:
            - For widgets_values arrays, use 0-based indexing
            - For node inputs, use the parameter name
            - Ensure the modified workflow is valid JSON
            - Only modify the specified parameters, leave everything else unchanged
            """
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert in ComfyUI workflow JSON structure. Generate precise modifications to workflow parameters based on user requirements."},
                    {"role": "user", "content": prompt}
                ]
            )
            
            modification_text = response.choices[0].message.content
            logger.info(f"Workflow modifications generated for query: {user_query[:50]}...")
            
            # Parse JSON response
            import re
            json_match = re.search(r'\{.*\}', modification_text, re.DOTALL)
            if json_match:
                modification_data = json.loads(json_match.group())
            else:
                # Fallback response
                modification_data = {
                    "success": False,
                    "modifications": [],
                    "error": "Unable to parse modification response"
                }
            
            return modification_data
            
        except Exception as e:
            logger.error(f"Error generating workflow modifications: {e}")
            return {
                "success": False,
                "modifications": [],
                "error": str(e)
            }