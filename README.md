# ComfyUI Workflow Backend

A FastAPI backend service for ComfyUI workflow chat interface with real-time WebSocket communication and AI-powered workflow analysis.

## Features

- **FastAPI**: Modern, fast web framework for building APIs
- **WebSocket Support**: Real-time chat communication with unique chat sessions
- **File Storage**: JSON-based workflow storage (no database required)
- **AI Integration**: OpenAI API for workflow analysis and chat responses
- **Async Support**: Full async/await support for better performance
- **Automatic Documentation**: Swagger UI and ReDoc documentation
- **Type Safety**: Pydantic models for data validation

## Quick Start

### Prerequisites

- Python 3.13+
- OpenAI API key

### Installation

1. **Clone the repository** (if not already done):
   ```bash
   git clone <your-repo-url>
   cd comfyui-workflow-backend
   ```

2. **Install dependencies**:
   ```bash
   pip install -e .
   ```

3. **Set up environment variables**:
   Create a `.env` file in the root directory:
   ```env
   API_HOST=0.0.0.0
   API_PORT=8000
   API_DEBUG=True
   OPENAI_API_KEY=your-openai-api-key-here
   OPENAI_MODEL=gpt-4
   WORKFLOWS_DIR=workflows
   SECRET_KEY=your-secret-key-here
   ```

4. **Run the application**:
   ```bash
   python main.py
   ```

   Or using uvicorn directly:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. **Access the API**:
   - API: http://localhost:8000
   - Interactive docs: http://localhost:8000/docs
   - WebSocket: ws://localhost:8000/ws/{chat_id}

## API Endpoints

### Health Check
- `GET /health` - Health check endpoint
- `GET /health/ready` - Readiness check endpoint

### Workflows
- `POST /workflows/upload` - Upload a ComfyUI workflow JSON
- `GET /workflows/{chat_id}` - Get workflow by chat_id
- `DELETE /workflows/{chat_id}` - Delete workflow by chat_id
- `GET /workflows` - List all workflows

### WebSocket
- `WS /ws/{chat_id}` - WebSocket connection for real-time chat

## Usage

### 1. Upload a Workflow

```bash
curl -X POST "http://localhost:8000/workflows/upload" \
  -H "Content-Type: application/json" \
  -d '{
    "chat_id": "user123",
    "workflow_data": {
      "nodes": [...],
      "links": [...]
    }
  }'
```

### 2. Connect via WebSocket

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/user123');

ws.onmessage = function(event) {
  const message = JSON.parse(event.data);
  console.log('Received:', message);
};

// Send a message
ws.send(JSON.stringify({
  message: "Hello, can you explain this workflow?"
}));
```

### 3. WebSocket Message Types

- `workflow_analysis`: Workflow analysis results from AI
- `workflow_inputs`: Required inputs for the workflow
- `chat_message`: Regular chat messages
- `error`: Error messages
- `success`: Success messages

## Project Structure

```
comfyui-workflow-backend/
├── main.py                 # FastAPI application entry point
├── config.py              # Configuration settings
├── websocket_manager.py   # WebSocket connection management
├── db/                    # Database layer (file storage)
│   ├── __init__.py
│   ├── database.py        # File storage management
│   └── models.py          # Pydantic models
├── services/              # Business logic layer
│   ├── __init__.py
│   ├── workflow_service.py # Workflow business logic
│   └── llm_service.py     # OpenAI API integration
├── routers/               # API routes layer
│   ├── __init__.py
│   ├── health.py          # Health check routes
│   ├── workflows.py       # Workflow management routes
│   └── websocket.py       # WebSocket routes
├── workflows/             # Workflow JSON files storage
├── pyproject.toml         # Project dependencies
├── .gitignore
└── README.md
```

## Configuration

The application uses environment variables for configuration. See `config.py` for all available settings.

## Workflow Storage

Workflows are stored as JSON files in the `workflows/` directory with the format `{chat_id}.json`.

## Development

### Install development dependencies:
```bash
pip install -e ".[dev]"
```

### Run tests:
```bash
pytest
```

### Code formatting:
```bash
black .
isort .
```

### Linting:
```bash
flake8
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

[Add your license here]
