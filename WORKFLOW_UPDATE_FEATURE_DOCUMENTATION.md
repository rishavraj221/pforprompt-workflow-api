# Workflow Update Feature Documentation

## Overview

The Workflow Update Feature enables intelligent modification of ComfyUI workflows based on natural language user queries. When users send messages that require workflow changes (e.g., "I want to generate 5 images" or "Generate aliens in the milky way"), the system automatically detects these requirements and updates the workflow accordingly.

## Key Features

- **Intelligent Query Analysis**: Uses LLM to detect if a user query requires workflow modifications
- **Smart Parameter Updates**: Automatically identifies and updates specific workflow parameters
- **Real-time Progress Updates**: Provides live feedback through WebSocket messages
- **Seamless Integration**: Works within existing chat flow without requiring new routes
- **Comprehensive Error Handling**: Graceful fallback to regular chat responses when updates aren't needed

## How It Works

### 1. Query Processing Flow

```
User Message → Query Analysis → Workflow Detection → Parameter Updates → Progress Updates → Completion
```

1. **User sends message** via WebSocket
2. **System analyzes query** using LLM to determine if workflow updates are needed
3. **If updates needed**: System identifies specific parameters to modify
4. **System applies modifications** to the workflow JSON
5. **System saves updated workflow** and notifies user
6. **If no updates needed**: System provides regular chat response

### 2. Supported Modifications

The system can intelligently modify these common workflow parameters:

| Parameter | Node Type | Description | Example Query |
|-----------|-----------|-------------|---------------|
| `batch_size` | EmptyLatentImage | Number of images to generate | "Generate 5 images" |
| `width/height` | EmptyLatentImage | Image dimensions | "Make it 1024x768" |
| `positive_prompt` | CLIPTextEncode | Positive text prompt | "Generate aliens in space" |
| `negative_prompt` | CLIPTextEncode | Negative text prompt | "No blurry images" |
| `steps` | KSampler | Sampling steps | "Use 30 steps" |
| `cfg` | KSampler | CFG scale | "Increase guidance to 12" |
| `ckpt_name` | CheckpointLoaderSimple | Model checkpoint | "Use SDXL model" |

## WebSocket Message Types

### New Message Types Added

#### 1. WORKFLOW_UPDATE_DETECTED
Sent when system detects a query may require workflow modifications.

```json
{
  "type": "workflow_update_detected",
  "chat_id": "chat_123",
  "data": {
    "message": "Detected that your query may require workflow modifications",
    "user_query": "I want to generate 5 images",
    "timestamp": 1705312200.123
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 2. WORKFLOW_UPDATE_ANALYSIS
Sent after analyzing what modifications are needed.

```json
{
  "type": "workflow_update_analysis",
  "chat_id": "chat_123",
  "data": {
    "message": "Analyzing workflow modifications needed...",
    "reason": "User requested 5 images, updating batch_size parameter",
    "confidence": 0.95,
    "modifications_count": 1,
    "user_query": "I want to generate 5 images"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 3. WORKFLOW_UPDATE_PROGRESS
Sent during the modification process.

```json
{
  "type": "workflow_update_progress",
  "chat_id": "chat_123",
  "data": {
    "message": "Applying workflow modifications...",
    "stage": "applying_modifications",
    "modifications_count": 1,
    "user_query": "I want to generate 5 images"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 4. WORKFLOW_UPDATE_COMPLETED
Sent when modifications are successfully applied.

```json
{
  "type": "workflow_update_completed",
  "chat_id": "chat_123",
  "data": {
    "message": "Workflow modifications completed successfully",
    "success": true,
    "modifications_applied": [
      {
        "node_id": 5,
        "parameter_path": "widgets_values[2]",
        "old_value": 1,
        "new_value": 5,
        "description": "Updated batch size to generate 5 images"
      }
    ],
    "workflow_updated": true,
    "reason": "User requested 5 images, updating batch_size parameter",
    "confidence": 0.95,
    "user_query": "I want to generate 5 images"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 5. WORKFLOW_UPDATE_FAILED
Sent when modifications fail.

```json
{
  "type": "workflow_update_failed",
  "chat_id": "chat_123",
  "data": {
    "message": "Workflow update failed",
    "error": "Node 5 not found in workflow",
    "user_query": "I want to generate 5 images"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## Frontend Integration Guide

### 1. WebSocket Connection

No changes needed to existing WebSocket connection setup. The feature works with existing connection:

```javascript
const chatId = "your_chat_id_here";
const ws = new WebSocket(`ws://localhost:8000/ws/${chatId}`);
```

### 2. Message Handling

Add handlers for the new message types:

```javascript
ws.onmessage = function(event) {
    const message = JSON.parse(event.data);
    
    switch(message.type) {
        case 'workflow_update_detected':
            handleWorkflowUpdateDetected(message.data);
            break;
            
        case 'workflow_update_analysis':
            handleWorkflowUpdateAnalysis(message.data);
            break;
            
        case 'workflow_update_progress':
            handleWorkflowUpdateProgress(message.data);
            break;
            
        case 'workflow_update_completed':
            handleWorkflowUpdateCompleted(message.data);
            break;
            
        case 'workflow_update_failed':
            handleWorkflowUpdateFailed(message.data);
            break;
            
        // ... existing handlers
    }
};
```

### 3. UI Components

#### Progress Indicator
Show a progress indicator during workflow updates:

```javascript
function handleWorkflowUpdateDetected(data) {
    showProgressIndicator("Analyzing your request...");
}

function handleWorkflowUpdateAnalysis(data) {
    updateProgressIndicator("Planning modifications...");
}

function handleWorkflowUpdateProgress(data) {
    updateProgressIndicator("Applying changes...");
}

function handleWorkflowUpdateCompleted(data) {
    hideProgressIndicator();
    showSuccessMessage(`Workflow updated! Applied ${data.modifications_applied.length} changes.`);
    
    // Show detailed changes
    displayModificationDetails(data.modifications_applied);
}

function handleWorkflowUpdateFailed(data) {
    hideProgressIndicator();
    showErrorMessage(`Update failed: ${data.error}`);
}
```

#### Modification Details Display
Show users what changes were made:

```javascript
function displayModificationDetails(modifications) {
    const detailsHtml = modifications.map((mod, index) => `
        <div class="modification-item">
            <strong>${index + 1}. ${mod.description}</strong><br>
            Node ${mod.node_id}: ${mod.old_value} → ${mod.new_value}
        </div>
    `).join('');
    
    document.getElementById('modification-details').innerHTML = detailsHtml;
}
```

### 4. User Experience Flow

#### Example 1: Batch Size Update
```
User: "I want to generate 5 images"
System: "Detected that your query may require workflow modifications"
System: "Analyzing workflow modifications needed..."
System: "Applying workflow modifications..."
System: "✅ Workflow updated successfully! Applied 1 modification(s):
        1. Updated batch size to generate 5 images
           Node 5: 1 → 5"
```

#### Example 2: Prompt Update
```
User: "Generate hypothetical aliens in the milky way in another universe"
System: "Detected that your query may require workflow modifications"
System: "Analyzing workflow modifications needed..."
System: "Applying workflow modifications..."
System: "✅ Workflow updated successfully! Applied 2 modification(s):
        1. Updated positive prompt for alien generation
           Node 6: 'aesthetic office next gen' → 'hypothetical aliens in the milky way in another universe'
        2. Updated negative prompt to avoid unwanted elements
           Node 7: 'blurry, distorted, extra limbs, low quality, text, porn, sexual content, nudes' → 'blurry, distorted, extra limbs, low quality, text, porn, sexual content, nudes, humans, earth'"
```

#### Example 3: No Update Needed
```
User: "How does this workflow work?"
System: [Regular chat response about workflow explanation]
```

### 5. Error Handling

Handle cases where updates fail:

```javascript
function handleWorkflowUpdateFailed(data) {
    // Show error message to user
    showNotification({
        type: 'error',
        message: `Workflow update failed: ${data.error}`,
        duration: 5000
    });
    
    // Optionally, allow user to try again or provide manual editing
    showRetryOptions(data.user_query);
}
```

## Backend API Changes

### New Services Added

1. **WorkflowModificationService** (`services/workflow_modification_service.py`)
   - Main service for processing workflow update requests
   - Handles LLM analysis and parameter modifications

2. **Enhanced LLMService** (`services/llm_service.py`)
   - Added `analyze_workflow_update_intent()` method
   - Added `generate_workflow_modifications()` method

### New Models Added

1. **WorkflowModification** - Individual modification details
2. **WorkflowUpdateAnalysis** - Analysis results
3. **WorkflowUpdateResult** - Update operation results

### WebSocket Manager Enhancements

Added new methods to `ConnectionManager`:
- `send_workflow_update_detected()`
- `send_workflow_update_analysis()`
- `send_workflow_update_progress()`
- `send_workflow_update_completed()`
- `send_workflow_update_failed()`
- `process_workflow_update_request()`

## Testing

### Test Cases

1. **Batch Size Updates**
   - "Generate 3 images"
   - "I want 10 pictures"
   - "Make it batch of 2"

2. **Prompt Updates**
   - "Generate cats in space"
   - "Create a futuristic city"
   - "Make it more detailed"

3. **Parameter Updates**
   - "Use 30 steps"
   - "Increase quality to 1024x1024"
   - "Use CFG scale of 12"

4. **No Update Cases**
   - "How does this work?"
   - "What is this workflow for?"
   - "Explain the nodes"

### Manual Testing

1. Upload a workflow via the existing API
2. Connect to WebSocket
3. Send test queries and verify:
   - Correct message types are received
   - Modifications are applied correctly
   - Workflow file is updated
   - Progress updates are sent in sequence

## Configuration

No additional configuration required. The feature uses existing:
- OpenAI API key for LLM analysis
- Workflow storage system
- WebSocket infrastructure

## Performance Considerations

- LLM analysis adds ~2-3 seconds to response time
- Workflow modifications are applied in-memory before saving
- Progress updates provide real-time feedback to users
- Failed updates gracefully fall back to regular chat

## Security Considerations

- All modifications are validated before applying
- Workflow structure is verified after modifications
- Original workflow is preserved in case of failures
- User queries are logged for debugging (no sensitive data)

## Future Enhancements

1. **Modification History**: Track all changes made to workflows
2. **Undo/Redo**: Allow users to revert changes
3. **Batch Operations**: Handle multiple parameter changes in one request
4. **Custom Modifications**: Allow users to specify exact parameter changes
5. **Workflow Templates**: Pre-defined modification templates for common scenarios

## Support

For issues or questions about this feature:
1. Check WebSocket message logs for error details
2. Verify workflow structure is valid before modifications
3. Ensure LLM service is properly configured
4. Review modification confidence scores for accuracy

---

*This documentation covers the complete Workflow Update Feature implementation. The feature seamlessly integrates with existing systems while providing powerful workflow modification capabilities through natural language processing.*
