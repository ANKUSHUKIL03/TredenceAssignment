from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List
import uuid
from datetime import datetime, timezone

# Import workflow engine components
from models import (
    GraphDefinition,
    GraphCreateRequest,
    RunGraphRequest,
    RunGraphResponse,
    WorkflowRun,
)
from graph_engine import GraphEngine
from tool_registry import register_tool, list_tools
from code_review_tools import (
    extract_functions,
    check_complexity,
    detect_issues,
    suggest_improvements,
    calculate_quality_score,
)


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Workflow Graph Engine API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Register code review tools on startup
register_tool("extract_functions", extract_functions)
register_tool("check_complexity", check_complexity)
register_tool("detect_issues", detect_issues)
register_tool("suggest_improvements", suggest_improvements)
register_tool("calculate_quality_score", calculate_quality_score)


# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")  # Ignore MongoDB's _id field
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "Hello World"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    # Convert to dict and serialize datetime to ISO string for MongoDB
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    # Exclude MongoDB's _id field from the query results
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    # Convert ISO string timestamps back to datetime objects
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks


# ============ Workflow Graph Engine Endpoints ============

@api_router.post("/graph/create", response_model=GraphDefinition)
async def create_graph(request: GraphCreateRequest):
    """Create a new workflow graph definition"""
    try:
        # Create graph definition
        graph = GraphDefinition(
            name=request.name,
            description=request.description,
            nodes=request.nodes,
            edges=request.edges,
            entry_node=request.entry_node
        )
        
        # Store in MongoDB
        graph_dict = graph.model_dump()
        graph_dict['created_at'] = graph_dict['created_at'].isoformat()
        
        await db.graphs.insert_one(graph_dict)
        
        logger.info(f"Created graph: {graph.id} - {graph.name}")
        return graph
        
    except Exception as e:
        logger.error(f"Failed to create graph: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"Failed to create graph: {str(e)}")


@api_router.post("/graph/run", response_model=RunGraphResponse)
async def run_graph(request: RunGraphRequest):
    """Execute a workflow graph with initial state"""
    try:
        # Fetch graph from database
        graph_doc = await db.graphs.find_one({"id": request.graph_id}, {"_id": 0})
        
        if not graph_doc:
            raise HTTPException(status_code=404, detail=f"Graph '{request.graph_id}' not found")
        
        # Convert ISO string back to datetime
        if isinstance(graph_doc.get('created_at'), str):
            graph_doc['created_at'] = datetime.fromisoformat(graph_doc['created_at'])
        
        # Reconstruct graph
        graph = GraphDefinition(**graph_doc)
        
        # Create engine and execute
        engine = GraphEngine(graph)
        run = engine.execute(request.initial_state)
        
        # Store run in database
        run_dict = run.model_dump()
        run_dict['started_at'] = run_dict['started_at'].isoformat()
        if run_dict.get('completed_at'):
            run_dict['completed_at'] = run_dict['completed_at'].isoformat()
        
        # Serialize execution logs
        for log in run_dict['execution_logs']:
            log['timestamp'] = log['timestamp'].isoformat()
        
        await db.workflow_runs.insert_one(run_dict)
        
        logger.info(f"Executed graph: {graph.id}, Run ID: {run.id}, Status: {run.status}")
        
        # Return response
        return RunGraphResponse(
            run_id=run.id,
            status=run.status,
            final_state=run.final_state or run.current_state,
            execution_logs=run.execution_logs,
            error_message=run.error_message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to run graph: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to run graph: {str(e)}")


@api_router.get("/graph/state/{run_id}", response_model=WorkflowRun)
async def get_run_state(run_id: str):
    """Get the current state of a workflow run"""
    try:
        run_doc = await db.workflow_runs.find_one({"id": run_id}, {"_id": 0})
        
        if not run_doc:
            raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
        
        # Convert ISO strings back to datetime objects
        if isinstance(run_doc.get('started_at'), str):
            run_doc['started_at'] = datetime.fromisoformat(run_doc['started_at'])
        if run_doc.get('completed_at') and isinstance(run_doc['completed_at'], str):
            run_doc['completed_at'] = datetime.fromisoformat(run_doc['completed_at'])
        
        for log in run_doc['execution_logs']:
            if isinstance(log['timestamp'], str):
                log['timestamp'] = datetime.fromisoformat(log['timestamp'])
        
        return WorkflowRun(**run_doc)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get run state: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get run state: {str(e)}")


@api_router.get("/tools")
async def get_available_tools():
    """List all registered tools"""
    return {"tools": list_tools()}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()