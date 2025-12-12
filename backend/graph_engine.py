"""Core workflow graph execution engine"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone

from models import (
    GraphDefinition,
    NodeDefinition,
    EdgeDefinition,
    WorkflowRun,
    ExecutionLog,
)
from tool_registry import get_tool

logger = logging.getLogger(__name__)


class GraphEngine:
    """Engine for executing workflow graphs"""
    
    def __init__(self, graph: GraphDefinition):
        self.graph = graph
        self.nodes_map = {node.name: node for node in graph.nodes}
        self.edges_map = self._build_edges_map()
        
    def _build_edges_map(self) -> Dict[str, List[EdgeDefinition]]:
        """Build a map of outgoing edges for each node"""
        edges_map = {}
        for edge in self.graph.edges:
            if edge.from_node not in edges_map:
                edges_map[edge.from_node] = []
            edges_map[edge.from_node].append(edge)
        return edges_map
    
    def execute(self, initial_state: Dict[str, Any]) -> WorkflowRun:
        """Execute the workflow graph"""
        run = WorkflowRun(
            graph_id=self.graph.id,
            initial_state=initial_state,
            current_state=initial_state.copy(),
            current_node=self.graph.entry_node
        )
        
        try:
            current_node_name = self.graph.entry_node
            visited_nodes = set()
            
            # Safety counter to prevent infinite loops
            max_total_steps = 100
            step_counter = 0
            
            while current_node_name and step_counter < max_total_steps:
                step_counter += 1
                
                # Get current node
                if current_node_name not in self.nodes_map:
                    error_msg = f"Node '{current_node_name}' not found in graph"
                    logger.error(error_msg)
                    run.status = "failed"
                    run.error_message = error_msg
                    break
                
                current_node = self.nodes_map[current_node_name]
                run.current_node = current_node_name
                
                # Execute node (with loop support)
                try:
                    self._execute_node(current_node, run)
                except Exception as e:
                    error_msg = f"Error executing node '{current_node_name}': {str(e)}"
                    logger.error(error_msg, exc_info=True)
                    run.execution_logs.append(ExecutionLog(
                        node_name=current_node_name,
                        action="error",
                        message=error_msg
                    ))
                    run.status = "failed"
                    run.error_message = error_msg
                    break
                
                # Find next node based on edges
                next_node_name = self._find_next_node(current_node_name, run.current_state)
                
                if next_node_name:
                    current_node_name = next_node_name
                else:
                    # No more nodes to execute
                    run.execution_logs.append(ExecutionLog(
                        node_name=current_node_name,
                        action="completed",
                        message="Workflow completed - no outgoing edges"
                    ))
                    break
            
            if step_counter >= max_total_steps:
                run.status = "failed"
                run.error_message = "Maximum execution steps reached (possible infinite loop)"
            else:
                run.status = "completed"
                run.final_state = run.current_state.copy()
            
        except Exception as e:
            error_msg = f"Workflow execution failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            run.status = "failed"
            run.error_message = error_msg
        
        run.completed_at = datetime.now(timezone.utc)
        return run
    
    def _execute_node(self, node: NodeDefinition, run: WorkflowRun) -> None:
        """Execute a single node (with loop support)"""
        iteration = 0
        
        while iteration < node.max_iterations:
            iteration += 1
            
            # Log node execution start
            run.execution_logs.append(ExecutionLog(
                node_name=node.name,
                action="started",
                message=f"Executing node (iteration {iteration})"
            ))
            
            # Get and execute the tool
            tool_func = get_tool(node.tool_name)
            
            try:
                # Execute tool with current state
                result = tool_func(run.current_state)
                
                # Update state with result
                if isinstance(result, dict):
                    run.current_state.update(result)
                
                # Log successful execution
                run.execution_logs.append(ExecutionLog(
                    node_name=node.name,
                    action="completed",
                    message=f"Node executed successfully (iteration {iteration})",
                    state_snapshot=run.current_state.copy()
                ))
                
                # Check loop condition
                if node.loop_condition:
                    should_continue = self._evaluate_condition(node.loop_condition, run.current_state)
                    if not should_continue:
                        run.execution_logs.append(ExecutionLog(
                            node_name=node.name,
                            action="completed",
                            message=f"Loop condition no longer met after {iteration} iterations"
                        ))
                        break
                    else:
                        run.execution_logs.append(ExecutionLog(
                            node_name=node.name,
                            action="looping",
                            message=f"Loop condition still met, continuing iteration {iteration + 1}"
                        ))
                else:
                    # No loop condition, execute once
                    break
                    
            except Exception as e:
                error_msg = f"Tool '{node.tool_name}' failed: {str(e)}"
                logger.error(error_msg, exc_info=True)
                raise
        
        if iteration >= node.max_iterations and node.loop_condition:
            run.execution_logs.append(ExecutionLog(
                node_name=node.name,
                action="completed",
                message=f"Maximum iterations ({node.max_iterations}) reached for loop"
            ))
    
    def _find_next_node(self, current_node_name: str, state: Dict[str, Any]) -> Optional[str]:
        """Find the next node to execute based on edges and conditions"""
        if current_node_name not in self.edges_map:
            return None
        
        edges = self.edges_map[current_node_name]
        
        # Check edges with conditions first
        for edge in edges:
            if edge.condition:
                if self._evaluate_condition(edge.condition, state):
                    logger.info(f"Following edge to '{edge.to_node}' (condition met: {edge.condition})")
                    return edge.to_node
            else:
                # Unconditional edge
                logger.info(f"Following unconditional edge to '{edge.to_node}'")
                return edge.to_node
        
        return None
    
    def _evaluate_condition(self, condition: str, state: Dict[str, Any]) -> bool:
        """Evaluate a condition string against the current state"""
        try:
            # Create a safe evaluation context with only the state variables
            eval_context = state.copy()
            result = eval(condition, {"__builtins__": {}}, eval_context)
            return bool(result)
        except Exception as e:
            logger.warning(f"Failed to evaluate condition '{condition}': {e}")
            return False
