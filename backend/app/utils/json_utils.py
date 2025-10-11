"""
JSON utility functions for JSONGenie
"""
import json
from typing import Dict, Any, List, Optional, Union
import json


def safe_json_loads(json_string: str, default: Any = None) -> Any:
    """
    Safely parse JSON string with fallback to default value
    """
    try:
        return json.loads(json_string)
    except (json.JSONDecodeError, TypeError):
        return default


def safe_json_dumps(obj: Any, indent: int = 2, default: str = "null") -> str:
    """
    Safely serialize object to JSON string with fallback
    """
    try:
        return json.dumps(obj, indent=indent, ensure_ascii=False)
    except (TypeError, ValueError):
        return default


def get_nested_value(data: Dict[str, Any], path: str, default: Any = None) -> Any:
    """
    Get value from nested dictionary using dot notation path
    """
    keys = path.split('.')
    current = data
    
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default
    
    return current


def set_nested_value(data: Dict[str, Any], path: str, value: Any) -> None:
    """
    Set value in nested dictionary using dot notation path
    """
    keys = path.split('.')
    current = data
    
    for i, key in enumerate(keys[:-1]):
        if key not in current:
            current[key] = {}
        current = current[key]
    
    current[keys[-1]] = value


def flatten_json(data: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    """
    Flatten nested JSON structure with dot notation keys
    """
    items = []
    
    for key, value in data.items():
        new_key = f"{prefix}.{key}" if prefix else key
        
        if isinstance(value, dict):
            items.extend(flatten_json(value, new_key).items())
        else:
            items.append((new_key, value))
    
    return dict(items)


def is_valid_json_structure(data: Any) -> bool:
    """
    Check if data is a valid JSON-serializable structure
    """
    try:
        json.dumps(data)
        return True
    except (TypeError, ValueError):
        return False


def deep_merge(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deep merge two dictionaries
    """
    result = dict1.copy()
    
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    
    return result

def validate_json(data: Any, schema: Dict[str, Any]) -> bool:
    """
    Validate JSON data against a simple schema
    """
    if not isinstance(data, dict) or not isinstance(schema, dict):
        return False
    
    for key, value_type in schema.items():
        if key not in data or not isinstance(data[key], value_type):
            return False
    
    return True

def deep_diff(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute the deep difference between two dictionaries
    """
    diff = {}
    
    for key in dict1.keys() | dict2.keys():
        if key not in dict1:
            diff[key] = {"added": dict2[key]}
        elif key not in dict2:
            diff[key] = {"removed": dict1[key]}
        elif isinstance(dict1[key], dict) and isinstance(dict2[key], dict):
            nested_diff = deep_diff(dict1[key], dict2[key])
            if nested_diff:
                diff[key] = nested_diff
        elif dict1[key] != dict2[key]:
            diff[key] = {"from": dict1[key], "to": dict2[key]}
    
    return diff