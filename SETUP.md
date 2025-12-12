# Setup Guide

## Quick Start

### 1. Prerequisites
- Python 3.8 or higher
- MongoDB running on `localhost:27017`
- pip or pip3

### 2. Install Dependencies
```bash
cd /app/backend
pip install -r requirements.txt
```

### 3. Environment Configuration
The `.env` file is already configured:
```bash
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
CORS_ORIGINS="*"
```

### 4. Start MongoDB (if not running)
```bash
# On Ubuntu/Debian
sudo systemctl start mongodb

# On macOS with Homebrew
brew services start mongodb-community

# Or run manually
mongod --dbpath /path/to/data/directory
```

### 5. Run the Server

**Option A: Using uvicorn directly**
```bash
cd /app/backend
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

**Option B: Using supervisor**
```bash
sudo supervisorctl start backend
```

### 6. Verify Installation
```bash
# Check server is running
curl http://localhost:8001/api/

# Should return: {"message": "Hello World"}

# Check available tools
curl http://localhost:8001/api/tools

# Should list 5 registered tools
```

### 7. Run Test Suite
```bash
cd /app/backend
python test_workflow.py
```

This will:
- Create a code review workflow graph
- Test with high-quality code (passes immediately)
- Test with medium-quality code  
- Test with poor-quality code (loops and suggests improvements)
- Display detailed results

## API Documentation

Once the server is running, access interactive API docs:
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

## Troubleshooting

### Server won't start
```bash
# Check if MongoDB is running
sudo systemctl status mongodb

# Check logs
tail -f /var/log/supervisor/backend.*.log

# Check port availability
lsof -i :8001
```

### MongoDB connection errors
- Verify MongoDB is running on port 27017
- Check MONGO_URL in `.env` file
- Ensure MongoDB is accepting connections

### Import errors
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

## What's Included

### Core Files
- `server.py` - FastAPI application with all endpoints
- `models.py` - Pydantic models for type safety
- `graph_engine.py` - Workflow execution engine
- `tool_registry.py` - Tool management system
- `code_review_tools.py` - Sample workflow implementation
- `workflow_examples.py` - Example graph definitions
- `test_workflow.py` - Comprehensive test suite

### API Endpoints
- `POST /api/graph/create` - Create new workflow graph
- `POST /api/graph/run` - Execute a graph
- `GET /api/graph/state/{run_id}` - Get run state
- `GET /api/tools` - List available tools

### Features Demonstrated
✓ Node-based workflow execution  
✓ State management between nodes  
✓ Conditional branching  
✓ Looping with conditions  
✓ Tool registry system  
✓ MongoDB persistence  
✓ Detailed execution logs  
✓ Safety mechanisms (max iterations)  

## Next Steps

1. Review the README.md for complete documentation
2. Explore the code structure
3. Try creating custom workflows
4. Register your own tools
5. Experiment with different graph structures

## Support

For questions or issues:
1. Check the README.md for detailed explanations
2. Review code comments in source files
3. Test with the provided test_workflow.py script
4. Examine execution logs for debugging
