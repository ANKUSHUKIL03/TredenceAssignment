"""Example workflows - Code Review Mini-Agent"""
from models import GraphCreateRequest, NodeDefinition, EdgeDefinition


def get_code_review_workflow() -> GraphCreateRequest:
    """Create a code review workflow graph"""
    return GraphCreateRequest(
        name="Code Review Mini-Agent",
        description="Analyzes code, detects issues, and suggests improvements until quality threshold is met",
        nodes=[
            NodeDefinition(
                name="extract_functions",
                tool_name="extract_functions",
                loop_condition=None
            ),
            NodeDefinition(
                name="check_complexity",
                tool_name="check_complexity",
                loop_condition=None
            ),
            NodeDefinition(
                name="detect_issues",
                tool_name="detect_issues",
                loop_condition=None
            ),
            NodeDefinition(
                name="suggest_improvements",
                tool_name="suggest_improvements",
                loop_condition=None
            ),
            NodeDefinition(
                name="calculate_quality",
                tool_name="calculate_quality_score",
                loop_condition="not passed_quality_check and iteration < 3",
                max_iterations=3
            ),
        ],
        edges=[
            EdgeDefinition(from_node="extract_functions", to_node="check_complexity"),
            EdgeDefinition(from_node="check_complexity", to_node="detect_issues"),
            EdgeDefinition(from_node="detect_issues", to_node="suggest_improvements"),
            EdgeDefinition(from_node="suggest_improvements", to_node="calculate_quality"),
            # Conditional edge: if quality not met and iterations < 3, loop back
            EdgeDefinition(
                from_node="calculate_quality",
                to_node="check_complexity",
                condition="not passed_quality_check and iteration < 3"
            ),
        ],
        entry_node="extract_functions"
    )


# Sample code for testing the workflow
SAMPLE_CODE = '''
def process_data(data):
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
