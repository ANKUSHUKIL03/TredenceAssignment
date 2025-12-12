# Workflow Graph Engine

A minimal, production-ready workflow engine (similar to LangGraph) built with FastAPI and Python. This engine supports defining workflows as directed graphs with nodes, edges, conditional branching, and looping.

## 🎯 Features

### Core Engine Capabilities
- **Nodes**: Python functions (tools) that read and modify shared state
- **State Management**: Type-safe state flowing between nodes using Pydantic models
- **Edges**: Define execution order with simple mappings
- **Conditional Branching**: Route to different nodes based on state conditions
- **Looping**: Repeat node execution until a condition is met (with safety limits)
- **Execution Logging**: Detailed logs of each step in the workflow
- **Persistence**: Store graphs and runs in MongoDB

### API Endpoints
- `POST /api/graph/create` - Create a new workflow graph
- `POST /api/graph/run` - Execute a graph with initial state
- `GET /api/graph/state/{run_id}` - Get current state of a workflow run
- `GET /api/tools` - List all registered tools

## 🏗️ Architecture

### Project Structure
```
/app/backend/
├── server.py                 # FastAPI application & endpoints
├── models.py                 # Pydantic models for graphs, nodes, states
├── graph_engine.py           # Core workflow execution engine
├── tool_registry.py          # Tool management system
├── code_review_tools.py      # Sample workflow tools
├── workflow_examples.py      # Example workflow definitions
└── requirements.txt          # Python dependencies
```

### Core Components

**1. GraphEngine** (`graph_engine.py`)
- Executes workflow graphs
- Handles node execution, edge traversal, and state management
- Supports loops and conditional branching
- Safety mechanisms to prevent infinite loops

**2. Tool Registry** (`tool_registry.py`)
- Global registry for tool functions
- Tools can be registered at startup or dynamically
- Simple function-based architecture

**3. Models** (`models.py`)
- Type-safe Pydantic models for all data structures
- Graph definitions, node definitions, edges
- Workflow runs and execution logs

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- MongoDB running on localhost:27017
- FastAPI and dependencies (see requirements.txt)

### Installation
```bash
cd /app/backend
pip install -r requirements.txt
```

### Running the Server
```bash
# Using uvicorn directly
uvicorn server:app --host 0.0.0.0 --port 8001

# Or using supervisor (if configured)
sudo supervisorctl start backend
```

### Testing the API
```bash
# Check if server is running
curl http://localhost:8001/api/

# List available tools
curl http://localhost:8001/api/tools
```

## 📚 Sample Workflow: Code Review Mini-Agent

The project includes a complete implementation of a code review workflow that:
1. **Extracts functions** from Python code
2. **Checks complexity** using cyclomatic complexity metrics
3. **Detects issues** (missing docstrings, bare except, global variables, etc.)
4. **Suggests improvements** based on detected issues
5. **Calculates quality score** and loops until threshold is met (or max iterations)

### Example Usage

**1. Create a Graph**
```bash
curl -X POST http://localhost:8001/api/graph/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Code Review Mini-Agent",
    "description": "Analyzes code and suggests improvements",
    "nodes": [
      {"name": "extract_functions", "tool_name": "extract_functions"},
      {"name": "check_complexity", "tool_name": "check_complexity"},
      {"name": "detect_issues", "tool_name": "detect_issues"},
      {"name": "suggest_improvements", "tool_name": "suggest_improvements"},
      {
        "name": "calculate_quality",
        "tool_name": "calculate_quality_score",
        "loop_condition": "not passed_quality_check and iteration < 3",
        "max_iterations": 3
      }
    ],
    "edges": [
      {"from_node": "extract_functions", "to_node": "check_complexity"},
      {"from_node": "check_complexity", "to_node": "detect_issues"},
      {"from_node": "detect_issues", "to_node": "suggest_improvements"},
      {"from_node": "suggest_improvements", "to_node": "calculate_quality"},
      {
        "from_node": "calculate_quality",
        "to_node": "check_complexity",
        "condition": "not passed_quality_check and iteration < 3"
      }
    ],
    "entry_node": "extract_functions"
  }'
```

**Response:**
```json
{
  "id": "d0b2945c-7674-4e98-9d08-03527ad546d9",
  "name": "Code Review Mini-Agent",
  "created_at": "2025-12-12T03:02:53.916552Z",
  ...
}
```

**2. Run the Graph**
```bash
curl -X POST http://localhost:8001/api/graph/run \
  -H "Content-Type: application/json" \
  -d '{
    "graph_id": "d0b2945c-7674-4e98-9d08-03527ad546d9",
    "initial_state": {
      "code": "def add(a, b):\n    return a + b"
    }
  }'
```

**Response:**
```json
{
  "run_id": "11a4e6fd-e700-4569-b740-fc6cf856596e",
  "status": "completed",
  "final_state": {
    "quality_score": 100,
    "passed_quality_check": true,
    "functions": [...],
    "issues": [...],
    "suggestions": [...]
  },
  "execution_logs": [...]
}
```

**3. Get Run State**
```bash
curl http://localhost:8001/api/graph/state/11a4e6fd-e700-4569-b740-fc6cf856596e
```

## 🔧 How It Works

### 1. Node Execution
Each node executes a tool function that:
- Receives the current state as input
- Performs its processing
- Returns updated state

### 2. Conditional Edges
Edges can have conditions (Python expressions):
```python
{
  "from_node": "calculate_quality",
  "to_node": "check_complexity",
  "condition": "not passed_quality_check and iteration < 3"
}
```
The condition is evaluated against the current state.

### 3. Looping
Nodes can have loop conditions:
```python
{
  "name": "calculate_quality",
  "tool_name": "calculate_quality_score",
  "loop_condition": "not passed_quality_check and iteration < 3",
  "max_iterations": 3
}
```
The node repeats until the condition is false or max iterations is reached.

### 4. State Flow
```
Initial State → Node 1 → Updated State → Node 2 → ... → Final State
```
Each node modifies the state, which flows to the next node.

## 🛠️ Creating Custom Workflows

### Step 1: Register Tools
```python
from tool_registry import register_tool

def my_custom_tool(state: dict) -> dict:
    # Process state
    state['processed'] = True
    return state

register_tool("my_tool", my_custom_tool)
```

### Step 2: Define Graph
```python
from models import GraphCreateRequest, NodeDefinition, EdgeDefinition

graph = GraphCreateRequest(
    name="My Workflow",
    nodes=[
        NodeDefinition(name="step1", tool_name="my_tool"),
        NodeDefinition(name="step2", tool_name="another_tool")
    ],
    edges=[
        EdgeDefinition(from_node="step1", to_node="step2")
    ],
    entry_node="step1"
)
```

### Step 3: Execute via API
Post the graph definition to `/api/graph/create`, then run it with `/api/graph/run`.

## 📊 Code Review Tools

The sample workflow includes these tools:

1. **extract_functions** - Parses code and extracts function definitions
2. **check_complexity** - Calculates cyclomatic complexity for each function
3. **detect_issues** - Identifies code smells:
   - Missing docstrings
   - Bare except clauses
   - Global variable usage
   - Long lines (>100 chars)
   - TODO/FIXME comments
4. **suggest_improvements** - Generates actionable suggestions based on issues
5. **calculate_quality_score** - Computes overall quality score (0-100)

## 🧪 Testing

### Test Graph Creation
```bash
# Should return graph with ID
curl -X POST http://localhost:8001/api/graph/create -H "Content-Type: application/json" -d @graph_definition.json
```

### Test Execution with Good Code
```bash
# Should pass quality check (score >= 70) without looping
curl -X POST http://localhost:8001/api/graph/run -H "Content-Type: application/json" -d '{
  "graph_id": "<graph_id>",
  "initial_state": {
    "code": "def add(a, b):\n    \"\"\"Add two numbers.\"\"\"\n    return a + b"
  }
}'
```

### Test Execution with Poor Code
```bash
# Should fail quality check and loop/suggest improvements
curl -X POST http://localhost:8001/api/graph/run -H "Content-Type: application/json" -d '{
  "graph_id": "<graph_id>",
  "initial_state": {
    "code": "def foo(x):\n    global y\n    try:\n        pass\n    except:\n        pass"
  }
}'
```

### Test State Retrieval
```bash
curl http://localhost:8001/api/graph/state/<run_id>
```

## 🎯 What the Engine Supports

### ✅ Implemented Features
- [x] Node-based workflow execution
- [x] State management with Pydantic models
- [x] Simple edge definitions
- [x] Conditional branching based on state
- [x] Looping with configurable conditions
- [x] Tool registry system
- [x] Complete FastAPI endpoints
- [x] MongoDB persistence for graphs and runs
- [x] Detailed execution logging
- [x] Safety limits (max iterations, max steps)
- [x] Sample workflow (Code Review Mini-Agent)

### ⚠️ Not Implemented (Future Improvements)
- [ ] WebSocket streaming for real-time logs
- [ ] Async/background execution for long-running workflows
- [ ] Dynamic graph modification during execution
- [ ] Parallel node execution
- [ ] Workflow visualization
- [ ] Tool versioning
- [ ] Rollback/retry mechanisms
- [ ] More sophisticated error handling and recovery

## 🔒 Design Decisions

1. **Synchronous Execution**: Simpler to implement and debug; async can be added later
2. **Eval for Conditions**: Uses Python's `eval()` with restricted context for flexibility
3. **MongoDB Storage**: Leverages existing setup; easy to switch to other databases
4. **Function-based Tools**: Simple and flexible; can be extended to class-based
5. **Safety Limits**: Max iterations and max total steps prevent infinite loops

## 🚧 Improvements with More Time

1. **Async Execution**: Use FastAPI BackgroundTasks or Celery for long-running workflows
2. **WebSocket Streaming**: Real-time log streaming for monitoring
3. **Better Condition Evaluation**: Replace `eval()` with safer expression parser
4. **Parallel Execution**: Execute independent nodes in parallel
5. **Graph Visualization**: Generate visual representations of workflows
6. **More Examples**: Additional workflow examples (summarization, data quality)
7. **Testing**: Comprehensive unit and integration tests
8. **Documentation**: API documentation with OpenAPI/Swagger
9. **Authentication**: Add API key authentication for production use
10. **Metrics**: Track execution time, success rates, etc.

## 📝 API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

## 🤝 Contributing

This is a demonstration project. Key areas for contribution:
- Additional workflow examples
- More sophisticated tools
- Better error handling
- Performance optimizations
- Test coverage

## 📄 License

This project is provided as-is for demonstration purposes.

---

**Built with**: FastAPI, Python, MongoDB, Pydantic
**Author**: AI Engineering Assignment
**Date**: December 2025
