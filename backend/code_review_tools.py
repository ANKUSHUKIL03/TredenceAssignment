"""Code review tools for the sample workflow"""
import re
from typing import Dict, Any, List


def extract_functions(state: Dict[str, Any]) -> Dict[str, Any]:
    """Extract functions from code"""
    code = state.get('code', '')
    
    # Simple regex to find function definitions
    function_pattern = r'def\s+(\w+)\s*\([^)]*\):'
    functions = re.findall(function_pattern, code)
    
    # Extract function bodies (simplified)
    function_details = []
    for func_name in functions:
        # Find the function and estimate its length
        pattern = rf'def\s+{func_name}\s*\([^)]*\):.*?(?=\ndef\s+|\nclass\s+|\Z)'
        match = re.search(pattern, code, re.DOTALL)
        if match:
            func_body = match.group(0)
            lines = len(func_body.split('\n'))
            function_details.append({
                'name': func_name,
                'lines': lines,
                'body': func_body
            })
    
    state['functions'] = function_details
    state['function_count'] = len(function_details)
    return state


def check_complexity(state: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate complexity metrics for extracted functions"""
    functions = state.get('functions', [])
    
    complexity_issues = []
    total_complexity = 0
    
    for func in functions:
        func_body = func.get('body', '')
        
        # Simple cyclomatic complexity estimation
        # Count decision points: if, for, while, elif, except, and, or
        decision_keywords = ['if ', 'elif ', 'for ', 'while ', 'except ', ' and ', ' or ']
        complexity = 1  # Base complexity
        
        for keyword in decision_keywords:
            complexity += func_body.count(keyword)
        
        func['complexity'] = complexity
        total_complexity += complexity
        
        # Flag high complexity functions
        if complexity > 10:
            complexity_issues.append({
                'function': func['name'],
                'complexity': complexity,
                'severity': 'high' if complexity > 15 else 'medium'
            })
        elif func['lines'] > 50:
            complexity_issues.append({
                'function': func['name'],
                'complexity': complexity,
                'severity': 'medium',
                'reason': 'Function too long'
            })
    
    state['complexity_issues'] = complexity_issues
    state['avg_complexity'] = total_complexity / len(functions) if functions else 0
    return state


def detect_issues(state: Dict[str, Any]) -> Dict[str, Any]:
    """Detect basic code issues and smells"""
    code = state.get('code', '')
    functions = state.get('functions', [])
    
    issues = []
    
    # Check for common issues
    # 1. Missing docstrings
    for func in functions:
        func_body = func.get('body', '')
        if '"""' not in func_body and "'''" not in func_body:
            issues.append({
                'type': 'missing_docstring',
                'function': func['name'],
                'severity': 'low',
                'message': f"Function '{func['name']}' missing docstring"
            })
    
    # 2. Use of global variables
    if 'global ' in code:
        issues.append({
            'type': 'global_usage',
            'severity': 'medium',
            'message': 'Use of global variables detected'
        })
    
    # 3. Bare except clauses
    if re.search(r'except\s*:', code):
        issues.append({
            'type': 'bare_except',
            'severity': 'medium',
            'message': 'Bare except clause found (should specify exception type)'
        })
    
    # 4. Long lines
    long_lines = [i+1 for i, line in enumerate(code.split('\n')) if len(line) > 100]
    if long_lines:
        issues.append({
            'type': 'line_length',
            'severity': 'low',
            'message': f'Lines exceed 100 characters: {long_lines[:5]}'
        })
    
    # 5. TODO/FIXME comments
    todos = len(re.findall(r'#.*TODO|#.*FIXME', code, re.IGNORECASE))
    if todos > 0:
        issues.append({
            'type': 'todos',
            'severity': 'info',
            'message': f'Found {todos} TODO/FIXME comments'
        })
    
    state['issues'] = issues
    state['issue_count'] = len([i for i in issues if i['severity'] in ['high', 'medium']])
    return state


def suggest_improvements(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate improvement suggestions based on detected issues"""
    complexity_issues = state.get('complexity_issues', [])
    issues = state.get('issues', [])
    functions = state.get('functions', [])
    
    suggestions = []
    
    # Suggestions for complexity
    for comp_issue in complexity_issues:
        if comp_issue['complexity'] > 15:
            suggestions.append({
                'category': 'complexity',
                'priority': 'high',
                'suggestion': f"Refactor '{comp_issue['function']}' (complexity: {comp_issue['complexity']}) - consider breaking into smaller functions"
            })
        elif comp_issue.get('reason') == 'Function too long':
            suggestions.append({
                'category': 'complexity',
                'priority': 'medium',
                'suggestion': f"Function '{comp_issue['function']}' is too long - consider splitting into logical sub-functions"
            })
    
    # Suggestions for detected issues
    issue_groups = {}
    for issue in issues:
        issue_type = issue['type']
        if issue_type not in issue_groups:
            issue_groups[issue_type] = []
        issue_groups[issue_type].append(issue)
    
    if 'missing_docstring' in issue_groups:
        suggestions.append({
            'category': 'documentation',
            'priority': 'medium',
            'suggestion': f"Add docstrings to {len(issue_groups['missing_docstring'])} functions"
        })
    
    if 'bare_except' in issue_groups:
        suggestions.append({
            'category': 'error_handling',
            'priority': 'high',
            'suggestion': 'Replace bare except clauses with specific exception types'
        })
    
    if 'global_usage' in issue_groups:
        suggestions.append({
            'category': 'design',
            'priority': 'high',
            'suggestion': 'Avoid global variables - use function parameters or class attributes'
        })
    
    state['suggestions'] = suggestions
    state['iteration'] = state.get('iteration', 0) + 1
    return state


def calculate_quality_score(state: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate overall quality score"""
    # Start with base score
    score = 100
    
    # Deduct for issues
    issues = state.get('issues', [])
    for issue in issues:
        if issue['severity'] == 'high':
            score -= 15
        elif issue['severity'] == 'medium':
            score -= 10
        elif issue['severity'] == 'low':
            score -= 5
    
    # Deduct for complexity
    complexity_issues = state.get('complexity_issues', [])
    for comp_issue in complexity_issues:
        if comp_issue['severity'] == 'high':
            score -= 15
        elif comp_issue['severity'] == 'medium':
            score -= 10
    
    # Deduct for missing docstrings
    functions = state.get('functions', [])
    function_count = len(functions)
    if function_count > 0:
        docstring_ratio = len([f for f in functions if '"""' in f.get('body', '')]) / function_count
        score -= int((1 - docstring_ratio) * 10)
    
    # Ensure score doesn't go below 0
    score = max(0, score)
    
    state['quality_score'] = score
    state['passed_quality_check'] = score >= 70
    
    return state
