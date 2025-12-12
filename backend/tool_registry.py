from typing import Dict, Callable, Any
import logging

logger = logging.getLogger(__name__)

# Global tool registry
_TOOL_REGISTRY: Dict[str, Callable] = {}


def register_tool(name: str, func: Callable) -> None:
    """Register a tool function in the registry"""
    _TOOL_REGISTRY[name] = func
    logger.info(f"Registered tool: {name}")


def get_tool(name: str) -> Callable:
    """Retrieve a tool function from the registry"""
    if name not in _TOOL_REGISTRY:
        raise ValueError(f"Tool '{name}' not found in registry. Available tools: {list(_TOOL_REGISTRY.keys())}")
    return _TOOL_REGISTRY[name]


def list_tools() -> list[str]:
    """List all registered tools"""
    return list(_TOOL_REGISTRY.keys())


def clear_registry() -> None:
    """Clear all registered tools (useful for testing)"""
    _TOOL_REGISTRY.clear()
    logger.info("Tool registry cleared")
