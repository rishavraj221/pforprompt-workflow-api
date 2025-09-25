# WebSocket API Documentation for Frontend Integration

## Overview

This document provides comprehensive documentation for integrating with the ComfyUI Workflow API WebSocket endpoints. The WebSocket connection enables real-time communication for chat sessions, workflow analysis, and workflow management.

## Base URL

```
ws://localhost:8000/ws/{chat_id}
```

## Connection Flow

### 1. Establish Connection

Connect to the WebSocket endpoint with a specific `chat_id`:

```javascript
const chatId = "your_chat_id_here";
const ws = new WebSocket(`ws://localhost:8000/ws/${chatId}`);
```

### 2. Initial Messages

Upon connection, you'll receive these messages in sequence:

1. **Welcome Message** (SUCCESS)
2. **Conversation History** (if exists) or **New Conversation** message
3. **Workflow Detection** (if workflow exists but no analysis)

## Message Types

### Incoming Messages (Server → Frontend)

#### 1. SUCCESS Messages
```json
{
  "type": "success",
  "chat_id": "chat_123",
  "data": {
    "message": "Connected to chat session: chat_123"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 2. ERROR Messages
```json
{
  "type": "error",
  "chat_id": "chat_123",
  "data": {
    "error": "Error message here"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 3. CHAT_MESSAGE Messages
```json
{
  "type": "chat_message",
  "chat_id": "chat_123",
  "data": {
    "message": "Hello, how can I help you?",
    "sender": "assistant",
    "timestamp": "2024-01-15T10:30:00Z",
    "is_history": false
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Note:** `is_history: true` indicates this is a historical message loaded from conversation history.

#### 4. WORKFLOW_EXECUTION Messages
```json
{
  "type": "workflow_execution",
  "chat_id": "chat_123",
  "data": {
    "status": "started",
    "execution_id": "exec_chat_123_1705312200.123",
    "message": "Workflow execution started",
    "queue_number": 0
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 5. WORKFLOW_STATUS Messages
```json
{
  "type": "workflow_status",
  "chat_id": "chat_123",
  "data": {
    "execution_id": "exec_chat_123_1705312200.123",
    "status": "submitted",
    "message": "Workflow submitted to ComfyUI successfully",
    "api_response": {
      "status": "success",
      "status_code": 200,
      "data": {
        "prompt_id": "abc123",
        "number": 1
      }
    }
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 6. WORKFLOW_PROGRESS Messages
```json
{
  "type": "workflow_progress",
  "chat_id": "chat_123",
  "data": {
    "execution_id": "exec_chat_123_1705312200.123",
    "status": "running",
    "queue_pending": 2,
    "queue_running": 1,
    "message": "Workflow is running. Queue: 2 pending, 1 running"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 7. WORKFLOW_COMPLETED Messages
```json
{
  "type": "workflow_completed",
  "chat_id": "chat_123",
  "data": {
    "execution_id": "exec_chat_123_1705312200.123",
    "status": "completed",
    "message": "Workflow execution completed successfully",
    "history_data": {
      "prompt_id": "abc123",
      "status": "success",
      "outputs": {
        "9": {
          "images": [
            {
              "filename": "ComfyUI_00001_.png",
              "subfolder": "",
              "type": "output"
            }
          ]
        }
      }
    }
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 8. WORKFLOW_ANALYSIS Messages
```json
{
  "type": "workflow_analysis",
  "chat_id": "chat_123",
  "data": {
    "chat_id": "chat_123",
    "workflow_summary": "This workflow generates high-quality images using Stable Diffusion with upscaling",
    "workflow_type": "Image Generation",
    "complexity_level": "Medium",
    "inputs": [
      {
        "name": "Prompt",
        "required": true,
        "description": "Text prompt for image generation",
        "default_value": null,
        "constraints": {}
      },
      {
        "name": "Negative Prompt",
        "required": false,
        "description": "Negative prompt to avoid certain elements",
        "default_value": "",
        "constraints": {}
      }
    ],
    "estimated_time": "2-3 minutes"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Note:** The `workflow_analysis` message includes all workflow inputs in the `inputs` array. There is no separate `workflow_inputs` message.

### Outgoing Messages (Frontend → Server)

#### 1. Regular Chat Messages
```json
{
  "message": "Hello, can you help me with this workflow?"
}
```

#### 2. Workflow Analysis Request
```json
{
  "type": "analyze_workflow"
}
```

#### 3. Workflow Execution Request
```json
{
  "type": "run_workflow",
  "queue_number": 0
}
```

#### 4. Workflow Status Request
```json
{
  "type": "workflow_status"
}
```

## Workflow Execution Commands

The WebSocket API supports natural language commands for workflow execution. Users can send any of the following phrases to trigger workflow execution:

### Text Commands
- "run the workflow"
- "execute workflow"
- "start workflow"
- "run workflow"
- "execute the workflow"
- "run it"
- "execute it"
- "start it"
- "go ahead"
- "let's run"
- "let's execute"
- "run now"
- "execute now"

### JSON Commands
```json
{
  "type": "run_workflow",
  "queue_number": 0
}
```

### Workflow Execution Flow

1. **User sends execution command** (text or JSON)
2. **System checks for workflow** in the chat session
3. **System validates** no other workflow is running
4. **System converts** workflow to ComfyUI API format
5. **System submits** workflow to ComfyUI backend
6. **System monitors** execution progress
7. **System sends updates** via WebSocket messages
8. **System notifies** when execution completes

## Complete Integration Example

```javascript
class WorkflowChatClient {
  constructor(chatId) {
    this.chatId = chatId;
    this.ws = null;
    this.messageHandlers = {
      success: this.handleSuccess.bind(this),
      error: this.handleError.bind(this),
      chat_message: this.handleChatMessage.bind(this),
      workflow_analysis: this.handleWorkflowAnalysis.bind(this),
      workflow_execution: this.handleWorkflowExecution.bind(this),
      workflow_status: this.handleWorkflowStatus.bind(this),
      workflow_progress: this.handleWorkflowProgress.bind(this),
      workflow_completed: this.handleWorkflowCompleted.bind(this)
    };
  }

  connect() {
    this.ws = new WebSocket(`ws://localhost:8000/ws/${this.chatId}`);
    
    this.ws.onopen = () => {
      console.log('Connected to chat session');
    };

    this.ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      const handler = this.messageHandlers[message.type];
      if (handler) {
        handler(message);
      } else {
        console.warn('Unknown message type:', message.type);
      }
    };

    this.ws.onclose = () => {
      console.log('Disconnected from chat session');
    };

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
  }

  // Message Handlers
  handleSuccess(message) {
    console.log('Success:', message.data.message);
    
    // Check if this is a workflow detection message
    if (message.data.message.includes('Workflow detected')) {
      this.showWorkflowAnalysisButton();
    }
  }

  handleError(message) {
    console.error('Error:', message.data.error);
    this.showError(message.data.error);
  }

  handleChatMessage(message) {
    const { message: text, sender, is_history } = message.data;
    
    if (is_history) {
      this.addHistoricalMessage(text, sender);
    } else {
      this.addMessage(text, sender);
    }
  }

  handleWorkflowAnalysis(message) {
    const analysis = message.data;
    this.displayWorkflowAnalysis(analysis);
    
    // Extract inputs from analysis for separate handling if needed
    if (analysis.inputs) {
      this.displayWorkflowInputs(analysis.inputs);
    }
  }

  handleWorkflowExecution(message) {
    const { status, execution_id, message: execMessage } = message.data;
    console.log(`Workflow execution ${status}:`, execMessage);
    this.updateExecutionStatus(status, execution_id, execMessage);
  }

  handleWorkflowStatus(message) {
    const { status, execution_id, message: statusMessage, api_response } = message.data;
    console.log(`Workflow status ${status}:`, statusMessage);
    this.updateExecutionStatus(status, execution_id, statusMessage);
    
    if (api_response) {
      console.log('API Response:', api_response);
    }
  }

  handleWorkflowProgress(message) {
    const { status, execution_id, queue_pending, queue_running, message: progressMessage } = message.data;
    console.log(`Workflow progress: ${progressMessage}`);
    this.updateProgressStatus(execution_id, queue_pending, queue_running, progressMessage);
  }

  handleWorkflowCompleted(message) {
    const { status, execution_id, message: completionMessage, history_data } = message.data;
    console.log(`Workflow completed: ${completionMessage}`);
    this.showWorkflowResults(execution_id, history_data);
  }

  // Action Methods
  sendMessage(text) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ message: text }));
    }
  }

  requestWorkflowAnalysis() {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: 'analyze_workflow' }));
    }
  }

  runWorkflow(queueNumber = 0) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ 
        type: 'run_workflow',
        queue_number: queueNumber 
      }));
    }
  }

  requestWorkflowStatus() {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: 'workflow_status' }));
    }
  }

  // UI Methods (implement based on your UI framework)
  showWorkflowAnalysisButton() {
    // Show button to trigger workflow analysis
    console.log('Show workflow analysis button');
  }

  showError(error) {
    // Display error to user
    console.error('Show error:', error);
  }

  addMessage(text, sender) {
    // Add message to chat UI
    console.log(`Add message: ${sender}: ${text}`);
  }

  addHistoricalMessage(text, sender) {
    // Add historical message to chat UI
    console.log(`Add historical message: ${sender}: ${text}`);
  }

  displayWorkflowAnalysis(analysis) {
    // Display workflow analysis in UI
    console.log('Display workflow analysis:', analysis);
  }

  displayWorkflowInputs(inputs) {
    // Display workflow inputs in UI
    console.log('Display workflow inputs:', inputs);
  }

  updateExecutionStatus(status, executionId, message) {
    // Update execution status in UI
    console.log(`Execution ${executionId} status: ${status} - ${message}`);
  }

  updateProgressStatus(executionId, pending, running, message) {
    // Update progress status in UI
    console.log(`Progress for ${executionId}: ${message} (Pending: ${pending}, Running: ${running})`);
  }

  showWorkflowResults(executionId, historyData) {
    // Display workflow results in UI
    console.log(`Workflow ${executionId} completed with results:`, historyData);
    
    // Extract and display output images/files
    if (historyData && historyData.outputs) {
      this.displayWorkflowOutputs(historyData.outputs);
    }
  }

  displayWorkflowOutputs(outputs) {
    // Display workflow output files (images, etc.)
    console.log('Workflow outputs:', outputs);
  }
}

// Usage
const client = new WorkflowChatClient('your_chat_id');
client.connect();

// Send a message
client.sendMessage('Hello!');

// Request workflow analysis
client.requestWorkflowAnalysis();

// Run workflow (natural language)
client.sendMessage('run the workflow');

// Run workflow (JSON command)
client.runWorkflow(0); // 0 = normal queue, -1 = front of queue

// Check workflow status
client.requestWorkflowStatus();
```

## Workflow Analysis Flow

### 1. Upload Workflow (REST API)
```javascript
// First, upload a workflow via REST API
const uploadWorkflow = async (chatId, workflowData) => {
  const response = await fetch('http://localhost:8000/workflows/upload', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      chat_id: chatId,
      workflow_data: workflowData
    })
  });
  
  return response.json();
};
```

### 2. Connect to WebSocket
```javascript
const client = new WorkflowChatClient(chatId);
client.connect();
```

### 3. Handle Workflow Detection
When you receive a "Workflow detected!" message, show a button or automatically trigger analysis.

### 4. Request Analysis
```javascript
client.requestWorkflowAnalysis();
```

### 5. Handle Results
The server will send:
- `SUCCESS`: "Starting workflow analysis..."
- `WORKFLOW_ANALYSIS`: Complete analysis data (includes inputs)
- `SUCCESS`: "Workflow analysis completed!"

## Error Handling

### Common Error Scenarios

1. **No Workflow Found**
   ```json
   {
     "type": "error",
     "data": {
       "error": "No workflow found for this chat session"
     }
   }
   ```

2. **Analysis Failed**
   ```json
   {
     "type": "error",
     "data": {
       "error": "Failed to analyze workflow"
     }
   }
   ```

3. **Connection Issues**
   - Handle `onclose` and `onerror` events
   - Implement reconnection logic if needed

## Data Schemas

### WorkflowAnalysis Schema
```typescript
interface WorkflowAnalysis {
  chat_id: string;
  workflow_summary: string;
  workflow_type: string;
  complexity_level: string;
  inputs: WorkflowInput[];
  estimated_time?: string;
}
```

### WorkflowInput Schema
```typescript
interface WorkflowInput {
  name: string;
  required: boolean;
  description: string;
  default_value?: any;
  constraints?: Record<string, any>;
}
```

### WebSocketMessage Schema
```typescript
interface WebSocketMessage {
  type: 'success' | 'error' | 'chat_message' | 'workflow_analysis';
  chat_id: string;
  data: Record<string, any>;
  timestamp: string;
}
```

## Best Practices

### 1. Connection Management
- Always check `readyState` before sending messages
- Implement reconnection logic for production
- Handle connection drops gracefully

### 2. Message Handling
- Always validate message structure before processing
- Handle unknown message types gracefully
- Implement proper error boundaries

### 3. UI/UX Considerations
- Show loading states during workflow analysis
- Display historical messages differently from new messages
- Provide clear feedback for all user actions

### 4. Performance
- Debounce rapid message sending
- Implement message queuing for offline scenarios
- Consider pagination for large conversation histories

## Testing

### Test Connection
```javascript
// Test basic connection
const testConnection = () => {
  const ws = new WebSocket('ws://localhost:8000/ws/test_chat');
  
  ws.onopen = () => console.log('✅ Connection successful');
  ws.onerror = (error) => console.log('❌ Connection failed:', error);
};
```

### Test Message Flow
```javascript
// Test complete message flow
const testMessageFlow = async () => {
  const client = new WorkflowChatClient('test_chat');
  client.connect();
  
  // Wait for connection
  await new Promise(resolve => setTimeout(resolve, 1000));
  
  // Send test message
  client.sendMessage('Test message');
  
  // Request workflow analysis
  client.requestWorkflowAnalysis();
};
```

## Support

For questions or issues with WebSocket integration, please refer to:
- API documentation: `/docs` endpoint
- Health check: `GET /health`
- Workflow management: `GET /workflows`

---

**Note:** This documentation is based on the current API version. Always check for updates and version compatibility.
