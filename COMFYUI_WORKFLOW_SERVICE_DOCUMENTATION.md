# ComfyUI Workflow Service

This service provides functionality to submit ComfyUI workflow JSON files directly to the ComfyUI backend service using the new `/api/workflow/fresh` endpoint.

## Overview

The `ComfyUIWorkflowService` service handles direct workflow submission to ComfyUI. It performs:

1. **Workflow Cleanup**: Removes localized names from workflow JSON
2. **Metadata Addition**: Adds frontend version information
3. **Direct Submission**: Sends workflow JSON directly to ComfyUI's `/api/workflow/fresh` endpoint

## Features

- ✅ Submit workflow JSON directly to ComfyUI
- ✅ Clean up workflow JSON (remove localized names)
- ✅ Add frontend version metadata
- ✅ Support for partial execution targets
- ✅ Queue management (front, normal, specific position)
- ✅ HTTP client for ComfyUI API communication
- ✅ Queue status and history retrieval

## Configuration

Add the following settings to your `.env` file or environment variables:

```env
# ComfyUI API Configuration
COMFYUI_API_URL=http://localhost:8188
COMFYUI_AUTH_TOKEN=your-auth-token
COMFYUI_API_KEY=your-api-key
COMFYUI_FRONTEND_VERSION=1.0.0
```

## API Endpoints

### Convert Workflow by Chat ID
```http
POST /workflows/{chat_id}/convert
```

**Parameters:**
- `queue_number` (int, optional): Queue position (-1 for front, 0 for normal, >0 for specific position)
- `queue_node_ids` (list, optional): List of node IDs for partial execution

**Response:**
```json
{
  "success": true,
  "payload": {
    "client_id": "uuid",
    "prompt": { /* ComfyUI API workflow */ },
    "extra_data": {
      "auth_token_comfy_org": "token",
      "api_key_comfy_org": "key",
      "extra_pnginfo": {
        "workflow": { /* ComfyUI workflow JSON */ }
      }
    }
  },
  "api_response": {
    "status": "success",
    "status_code": 200,
    "data": { /* ComfyUI response */ }
  },
  "message": "Workflow converted and submitted successfully"
}
```

### Convert Workflow Directly
```http
POST /workflows/convert
```

**Body:**
```json
{
  "workflow_data": { /* ComfyUI workflow JSON */ },
  "queue_number": 0,
  "queue_node_ids": ["node1", "node2"]
}
```

### Get Workflow Summary
```http
GET /workflows/{chat_id}/summary
```

**Response:**
```json
{
  "chat_id": "chat_123",
  "summary": {
    "total_nodes": 15,
    "total_links": 20,
    "node_types": {
      "LoadImage": 2,
      "KSampler": 1,
      "SaveImage": 1
    },
    "has_extra": true,
    "frontend_version": "1.0.0"
  }
}
```

### Get ComfyUI Queue Status
```http
GET /workflows/comfyui/queue
```

### Get ComfyUI History
```http
GET /workflows/comfyui/history?prompt_id=optional_prompt_id
```

## Usage Examples

### Python Code Example

```python
from services.comfyui_workflow_service import ComfyUIWorkflowService

# Initialize the service
workflow_service = ComfyUIWorkflowService()

# Load your workflow data
workflow_data = {
    "nodes": [
        {
            "id": "1",
            "class_type": "LoadImage",
            "title": "Load Image",
            "inputs": {
                "image": "example.jpg"
            }
        },
        # ... more nodes
    ],
    "links": [
        # ... connections
    ]
}

# Convert and submit workflow
result = await workflow_service.submit_workflow(
    workflow_data=workflow_data,
    queue_number=0,
    queue_node_ids=["1", "2"]
)

if result["success"]:
    print("Workflow submitted successfully!")
    print(f"API Response: {result['api_response']}")
else:
    print(f"Error: {result['error']}")
```

### cURL Example

```bash
# Convert workflow by chat ID
curl -X POST "http://localhost:8000/workflows/chat_123/convert" \
  -H "Content-Type: application/json" \
  -d '{
    "queue_number": 0,
    "queue_node_ids": ["node1", "node2"]
  }'

# Convert workflow directly
curl -X POST "http://localhost:8000/workflows/convert" \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_data": {
      "nodes": [...],
      "links": [...]
    },
    "queue_number": 0
  }'
```

## Conversion Process

The conversion process follows these steps:

1. **Prepare Workflow**: Clean up the workflow JSON by removing localized names
2. **Compress Widgets**: Filter out unconnected widget input slots
3. **Add Metadata**: Add frontend version and other metadata
4. **Create DTOs**: Create executable node data transfer objects
5. **Convert Format**: Convert to ComfyUI API format
6. **Clean Connections**: Remove connections to non-existent nodes
7. **Create Payload**: Construct the final API payload
8. **Submit**: Send to ComfyUI backend

## Error Handling

The service includes comprehensive error handling:

- **Validation Errors**: Invalid workflow data structure
- **Network Errors**: ComfyUI API connection issues
- **Conversion Errors**: Issues during workflow conversion
- **API Errors**: ComfyUI backend errors

All errors are logged and returned in a structured format for debugging.

## Dependencies

- `aiohttp`: HTTP client for ComfyUI API communication
- `pydantic`: Data validation and settings management
- `fastapi`: Web framework for API endpoints

## Testing

You can test the service using the provided API endpoints or by importing the service directly in your Python code. Make sure to have a ComfyUI instance running on the configured URL for full functionality.

## Troubleshooting

1. **Connection Issues**: Check that ComfyUI is running and accessible at the configured URL
2. **Authentication**: Ensure valid auth tokens and API keys are configured
3. **Workflow Format**: Verify that the workflow JSON follows ComfyUI's expected format
4. **Dependencies**: Make sure all required packages are installed

For more detailed error information, check the application logs.
