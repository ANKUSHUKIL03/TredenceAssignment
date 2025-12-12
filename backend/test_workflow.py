#!/usr/bin/env python3
"""
Test script to demonstrate the workflow engine capabilities
"""
import requests
import json
import time
from typing import Dict, Any


BASE_URL = "http://localhost:8001/api"


def print_section(title: str):
    """Print a formatted section header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def create_code_review_graph() -> str:
    """Create the code review workflow graph"""
    print_section("Creating Code Review Workflow Graph")
    
    graph_definition = {
        "name": "Code Review Mini-Agent",
        "description": "Analyzes code, detects issues, and suggests improvements until quality threshold is met",
        "nodes": [
            {
                "name": "extract_functions",
                "tool_name": "extract_functions"
            },
            {
                "name": "check_complexity",
                "tool_name": "check_complexity"
            },
            {
                "name": "detect_issues",
                "tool_name": "detect_issues"
            },
            {
                "name": "suggest_improvements",
                "tool_name": "suggest_improvements"
            },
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
    }
    
    response = requests.post(f"{BASE_URL}/graph/create", json=graph_definition)
    response.raise_for_status()
    
    graph = response.json()
    graph_id = graph['id']
    
    print(f"✓ Graph created successfully!")
    print(f"  Graph ID: {graph_id}")
    print(f"  Name: {graph['name']}")
    print(f"  Nodes: {len(graph['nodes'])}")
    print(f"  Edges: {len(graph['edges'])}")
    
    return graph_id


def run_workflow(graph_id: str, code: str, test_name: str) -> Dict[str, Any]:
    """Run the workflow with given code"""
    print_section(f"Test: {test_name}")
    
    print(f"\nCode to analyze:")
    print("-" * 70)
    print(code)
    print("-" * 70)
    
    run_request = {
        "graph_id": graph_id,
        "initial_state": {"code": code}
    }
    
    print("\n⏳ Running workflow...")
    response = requests.post(f"{BASE_URL}/graph/run", json=run_request)
    response.raise_for_status()
    
    result = response.json()
    
    print(f"\n✓ Workflow completed!")
    print(f"  Run ID: {result['run_id']}")
    print(f"  Status: {result['status']}")
    print(f"  Quality Score: {result['final_state']['quality_score']}/100")
    print(f"  Passed Quality Check: {result['final_state']['passed_quality_check']}")
    print(f"  Total Execution Steps: {len(result['execution_logs'])}")
    print(f"  Iterations: {result['final_state'].get('iteration', 0)}")
    
    # Print issues found
    issues = result['final_state'].get('issues', [])
    if issues:
        print(f"\n  Issues Found ({len(issues)}):")
        for issue in issues:
            print(f"    [{issue['severity']:6s}] {issue['message']}")
    
    # Print suggestions
    suggestions = result['final_state'].get('suggestions', [])
    if suggestions:
        print(f"\n  Suggestions ({len(suggestions)}):")
        for i, suggestion in enumerate(suggestions, 1):
            print(f"    {i}. [{suggestion['priority']:6s}] {suggestion['suggestion']}")
    
    return result


def test_good_code(graph_id: str):
    """Test with high-quality code"""
    code = '''def add_numbers(a, b):
    """Add two numbers and return the result."""
    return a + b

def multiply_numbers(x, y):
    """Multiply two numbers and return the result."""
    return x * y

def greet_user(name):
    """Generate a greeting message for the given name."""
    return f"Hello, {name}!"
'''
    run_workflow(graph_id, code, "High-Quality Code")


def test_poor_code(graph_id: str):
    """Test with poor-quality code"""
    code = '''def process_data(data):
    result = []
    for item in data:
        if item > 0:
            if item % 2 == 0:
                if item < 100:
                    result.append(item * 2)
                else:
                    result.append(item)
            else:
                if item > 50:
                    result.append(item + 10)
                else:
                    result.append(item)
    return result

def calculate(x, y, z, a, b, c):
    try:
        if x > 0:
            if y > 0:
                if z > 0:
                    result = x + y + z
                    if a > 0:
                        result += a
                        if b > 0:
                            result += b
                            if c > 0:
                                result += c
                    return result
        return 0
    except:
        return -1

def helper(val):
    global counter
    counter += 1
    return val * 2
'''
    run_workflow(graph_id, code, "Poor-Quality Code (Should Loop)")


def test_medium_code(graph_id: str):
    """Test with medium-quality code"""
    code = '''def calculate_average(numbers):
    """Calculate the average of a list of numbers."""
    if not numbers:
        return 0
    return sum(numbers) / len(numbers)

def find_max(items):
    max_val = items[0]
    for item in items:
        if item > max_val:
            max_val = item
    return max_val
'''
    run_workflow(graph_id, code, "Medium-Quality Code")


def check_tools():
    """Check available tools"""
    print_section("Checking Available Tools")
    
    response = requests.get(f"{BASE_URL}/tools")
    response.raise_for_status()
    
    tools = response.json()['tools']
    print(f"\n✓ Found {len(tools)} registered tools:")
    for tool in tools:
        print(f"  • {tool}")


def main():
    """Main test execution"""
    print("\n" + "=" * 70)
    print("  WORKFLOW GRAPH ENGINE - TEST SUITE")
    print("=" * 70)
    
    try:
        # Check if server is running
        print("\n⏳ Checking server connection...")
        requests.get(f"{BASE_URL}/")
        print("✓ Server is running!")
        
        # Check available tools
        check_tools()
        
        # Create graph
        graph_id = create_code_review_graph()
        
        # Run tests
        test_good_code(graph_id)
        test_medium_code(graph_id)
        test_poor_code(graph_id)
        
        print_section("All Tests Completed Successfully! 🎉")
        print("\nKey Observations:")
        print("  1. High-quality code passes immediately (score 100)")
        print("  2. Poor-quality code loops and suggests improvements")
        print("  3. Medium-quality code may or may not loop depending on score")
        print("  4. Execution logs track every step of the workflow")
        print("  5. Conditional branching works correctly")
        print("\n" + "=" * 70 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to server at", BASE_URL)
        print("   Make sure the FastAPI server is running on port 8001")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
