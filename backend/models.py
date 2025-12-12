from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, List, Optional, Any, Literal
from datetime import datetime, timezone
import uuid


class EdgeDefinition(BaseModel):
    """Defines a connection between nodes"""
    from_node: str
    to_node: str
    condition: Optional[str] = None  # Python expression evaluated against state


class NodeDefinition(BaseModel):
    """Defines a node in the workflow"""
    name: str
    tool_name: str  # Name of the tool function to execute
    loop_condition: Optional[str] = None  # If set, loop until condition is False
    max_iterations: int = 10  # Safety limit for loops


class GraphDefinition(BaseModel):
    """Complete graph definition with nodes and edges"""
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: Optional[str] = None
    nodes: List[NodeDefinition]
    edges: List[EdgeDefinition]
    entry_node: str  # Starting node name
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class GraphCreateRequest(BaseModel):
    """Request model for creating a graph"""
    name: str
    description: Optional[str] = None
    nodes: List[NodeDefinition]
    edges: List[EdgeDefinition]
    entry_node: str


class WorkflowState(BaseModel):
    """Workflow state that flows between nodes"""
    model_config = ConfigDict(extra="allow")  # Allow dynamic fields
    
    data: Dict[str, Any] = Field(default_factory=dict)


class ExecutionLog(BaseModel):
    """Single log entry during execution"""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    node_name: str
    action: str  # "started", "completed", "skipped", "error"
    message: str
    state_snapshot: Optional[Dict[str, Any]] = None


class WorkflowRun(BaseModel):
    """Represents a single execution run of a graph"""
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    graph_id: str
    status: Literal["running", "completed", "failed"] = "running"
    initial_state: Dict[str, Any]
    current_state: Dict[str, Any]
    final_state: Optional[Dict[str, Any]] = None
    execution_logs: List[ExecutionLog] = Field(default_factory=list)
    current_node: Optional[str] = None
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class RunGraphRequest(BaseModel):
    """Request model for running a graph"""
    graph_id: str
    initial_state: Dict[str, Any] = Field(default_factory=dict)


class RunGraphResponse(BaseModel):
    """Response model for graph execution"""
    run_id: str
    status: str
    final_state: Dict[str, Any]
    execution_logs: List[ExecutionLog]
    error_message: Optional[str] = None
