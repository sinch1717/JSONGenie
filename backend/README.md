# JSONGenie Backend

AI-Powered JSON Transformation Engine - Backend API

## Overview

JSONGenie Backend provides REST endpoints for generating JOLT specifications from natural language instructions using Large Language Models (LLMs). It supports multiple LLM providers through LangChain and includes a built-in JOLT executor.

## Features

- 🤖 **LLM-Powered Generation**: Convert natural language to JOLT specs
- ✅ **Validation**: Validate JOLT specifications before use
- 🔍 **Analysis**: Get detailed explanations of transformations
- 👁️ **Preview**: Test transformations with live data
- 🔌 **Provider-Agnostic**: Supports Gemini, OpenAI, and Anthropic
- 📚 **Auto-Generated Docs**: Swagger UI at `/docs`

## Prerequisites

- Python 3.11+
- pip or poetry
- LLM API key (Gemini, OpenAI, or Anthropic)

## Quick Start

### 1. Clone and Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
```

Edit `.env` and set your API key:
```bash
GEMINI_API_KEY=your_actual_api_key_here
```

### 3. Run the Server
```bash
uvicorn app.main:app --reload
```

The API will be available at: http://localhost:8000

Swagger UI docs: http://localhost:8000/docs

## API Endpoints

### Health Check
```bash
curl http://localhost:8000/health
```

### Generate JOLT Spec
```bash
curl -X POST "http://localhost:8000/api/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "source_json": {
      "user": {
        "name": "Alice",
        "email": "alice@example.com",
        "password": "secret"
      }
    },
    "instruction": "Move user fields to customer object and remove password",
    "options": {
      "run_preview": true
    }
  }'
```

**Response:**
```json
{
  "jolt_spec": [
    {
      "operation": "shift",
      "spec": {
        "user": {
          "name": "customer.name",
          "email": "customer.email"
        }
      }
    }
  ],
  "transformed_output": {
    "customer": {
      "name": "Alice",
      "email": "alice@example.com"
    }
  },
  "explanation": "Moved user.name and user.email to customer object and excluded password field"
}
```

### Validate JOLT Spec
```bash
curl -X POST "http://localhost:8000/api/validate" \
  -H "Content-Type: application/json" \
  -d '{
    "jolt_spec": [
      {
        "operation": "shift",
        "spec": {"name": "userName"}
      }
    ],
    "sample_json": {"name": "Alice", "age": 30}
  }'
```

### Analyze JOLT Spec
```bash
curl -X POST "http://localhost:8000/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "jolt_spec": [
      {
        "operation": "shift",
        "spec": {"name": "userName"}
      }
    ],
    "source_json": {"name": "Alice"}
  }'
```

### Preview Transformation
```bash
curl -X POST "http://localhost:8000/api/preview" \
  -H "Content-Type: application/json" \
  -d '{
    "source_json": {"name": "Alice", "age": 30},
    "jolt_spec": [
      {
        "operation": "shift",
        "spec": {"name": "userName"}
      }
    ]
  }'
```

## Running Tests
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest app/tests/test_routes.py

# Run with verbose output
pytest -v
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_HOST` | Server host | `0.0.0.0` |
| `APP_PORT` | Server port | `8000` |
| `ENVIRONMENT` | Environment (development/production) | `development` |
| `DEBUG` | Enable debug mode | `true` |
| `LLM_PROVIDER` | LLM provider (gemini/openai/anthropic) | `gemini` |
| `GEMINI_API_KEY` | Google Gemini API key | - |
| `LLM_TEMPERATURE` | LLM temperature (0.0 = deterministic) | `0.0` |
| `LLM_MAX_RETRIES` | Max retry attempts | `2` |

### Switching LLM Providers

To use OpenAI instead of Gemini:

1. Install the provider package:
```bash
pip install langchain-openai
```

2. Update `.env`:
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_key_here
```

3. Restart the server

No code changes required!

## Project Structure
```
backend/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Configuration management
│   ├── routes/
│   │   └── transform.py     # API endpoints
│   ├── ai_engine/
│   │   ├── llm_service.py   # LangChain LLM wrapper
│   │   ├── prompt_templates.py  # LLM prompts
│   │   └── jolt_executor.py # JOLT transformation engine
│   ├── models/
│   │   └── schemas.py       # Pydantic models
│   └── tests/               # Unit tests
├── requirements.txt
├── Dockerfile
└── README.md
```

## Docker Deployment

### Build Image
```bash
docker build -t jsongenie-backend .
```

### Run Container
```bash
docker run -d \
  --name jsongenie-backend \
  -p 8000:8000 \
  -e GEMINI_API_KEY=your_key_here \
  jsongenie-backend
```

### Using Docker Compose
```yaml
version: '3.8'
services:
  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      - GEMINI_API_KEY=${GEMINI_API_KEY}
      - ENVIRONMENT=production
      - DEBUG=false
    restart: unless-stopped
```

## JOLT Operations Supported

### 1. Shift (Move/Rename)
Moves data from one path to another.
```json
{
  "operation": "shift",
  "spec": {
    "oldField": "newField",
    "user.name": "customer.fullName"
  }
}
```

### 2. Remove (Delete)
Removes specified fields.
```json
{
  "operation": "remove",
  "spec": {
    "password": "",
    "user.ssn": ""
  }
}
```

### 3. Default (Add Defaults)
Adds fields with default values if they don't exist.
```json
{
  "operation": "default",
  "spec": {
    "status": "active",
    "version": "1.0"
  }
}
```

### 4. Modify (Transform Values)
Applies transformations to field values.
```json
{
  "operation": "modify-overwrite-beta",
  "spec": {
    "name": "=toUpper",
    "email": "=toLower"
  }
}
```

Supported transformations:
- `=toUpper` - Convert to uppercase
- `=toLower` - Convert to lowercase
- `=toString` - Convert to string
- `=toInteger` - Convert to integer

## Troubleshooting

### LLM API Key Not Working

1. Verify key is correctly set in `.env`
2. Check key has proper permissions
3. Verify billing is enabled (for paid APIs)

### Tests Failing
```bash
# Clear pytest cache
pytest --cache-clear

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Server Won't Start
```bash
# Check if port 8000 is already in use
lsof -i :8000

# Use a different port
uvicorn app.main:app --port 8001
```

## Development

### Adding a New Endpoint

1. Define request/response models in `app/models/schemas.py`
2. Add route handler in `app/routes/transform.py`
3. Write tests in `app/tests/test_routes.py`
4. Update API documentation

### Adding a New LLM Provider

1. Install provider's LangChain package
2. Add initialization method in `llm_service.py`
3. Update configuration in `config.py`
4. Add provider to `.env.example`

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- GitHub Issues: https://github.com/jsongenie/jsongenie/issues
- Documentation: https://github.com/jsongenie/jsongenie/wiki