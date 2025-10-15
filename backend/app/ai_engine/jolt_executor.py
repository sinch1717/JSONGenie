"""
JOLT Executor - Validates and executes JOLT transformations
Implements a Python-based JOLT interpreter for common operations.
"""

import json
import logging
from typing import Dict, Any, List
from copy import deepcopy

logger = logging.getLogger(__name__)


class JoltExecutor:
    """
    Executes and validates JOLT specifications.
    Supports: shift, remove, default, and modify-overwrite-beta operations.
    """
    
    SUPPORTED_OPERATIONS = ["shift", "remove", "default", "modify-overwrite-beta"]
    
    def __init__(self):
        """Initialize the JOLT executor."""
        self.max_operations = 100
    
    def validate_spec(self, jolt_spec: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validate a JOLT specification structure.
        
        Args:
            jolt_spec: List of JOLT operations
            
        Returns:
            Dict with 'valid' (bool), 'errors' (list), 'warnings' (list)
        """
        errors = []
        warnings = []
        
        try:
            # Check if it's a list
            if not isinstance(jolt_spec, list):
                errors.append("JOLT spec must be a list of operations")
                return {"valid": False, "errors": errors, "warnings": warnings}
            
            # Check if empty
            if len(jolt_spec) == 0:
                errors.append("JOLT spec cannot be empty")
                return {"valid": False, "errors": errors, "warnings": warnings}
            
            # Check operation count
            if len(jolt_spec) > self.max_operations:
                errors.append(f"JOLT spec exceeds maximum of {self.max_operations} operations")
                return {"valid": False, "errors": errors, "warnings": warnings}
            
            # Validate each operation
            for idx, operation in enumerate(jolt_spec):
                if not isinstance(operation, dict):
                    errors.append(f"Operation {idx}: must be a dictionary")
                    continue
                
                # Check for required keys
                if "operation" not in operation:
                    errors.append(f"Operation {idx}: missing 'operation' key")
                    continue
                
                op_type = operation["operation"]
                
                # Check if operation is supported
                if op_type not in self.SUPPORTED_OPERATIONS:
                    errors.append(
                        f"Operation {idx}: '{op_type}' is not supported. "
                        f"Supported: {', '.join(self.SUPPORTED_OPERATIONS)}"
                    )
                    continue
                
                # Check for spec key
                if "spec" not in operation:
                    errors.append(f"Operation {idx}: missing 'spec' key")
                    continue
                
                # Validate spec structure
                spec = operation["spec"]
                if not isinstance(spec, dict):
                    errors.append(f"Operation {idx}: 'spec' must be a dictionary")
            
            # Return validation result
            is_valid = len(errors) == 0
            
            if is_valid and len(jolt_spec) > 20:
                warnings.append(
                    f"Large spec with {len(jolt_spec)} operations may be slow"
                )
            
            return {
                "valid": is_valid,
                "errors": errors,
                "warnings": warnings
            }
            
        except Exception as e:
            logger.error(f"Error validating JOLT spec: {str(e)}")
            return {
                "valid": False,
                "errors": [f"Validation error: {str(e)}"],
                "warnings": warnings
            }
    
    def transform(self, source_json: Dict[str, Any], jolt_spec: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Execute a JOLT transformation on source JSON.
        
        Args:
            source_json: Input JSON object
            jolt_spec: List of JOLT operations
            
        Returns:
            Transformed JSON object
            
        Raises:
            ValueError: If spec is invalid or transformation fails
        """
        # Validate spec first
        validation = self.validate_spec(jolt_spec)
        if not validation["valid"]:
            raise ValueError(f"Invalid JOLT spec: {'; '.join(validation['errors'])}")
        
        # Deep copy to avoid modifying original
        result = deepcopy(source_json)
        
        try:
            # Execute each operation in sequence
            for idx, operation in enumerate(jolt_spec):
                op_type = operation["operation"]
                spec = operation["spec"]
                
                logger.debug(f"Executing operation {idx}: {op_type}")
                
                if op_type == "shift":
                    result = self._execute_shift(result, spec)
                elif op_type == "remove":
                    result = self._execute_remove(result, spec)
                elif op_type == "default":
                    result = self._execute_default(result, spec)
                elif op_type == "modify-overwrite-beta":
                    result = self._execute_modify(result, spec)
            
            return result
            
        except Exception as e:
            logger.error(f"Error executing JOLT transformation: {str(e)}")
            raise ValueError(f"Transformation failed: {str(e)}")
    
    def _execute_shift(self, data: Dict[str, Any], spec: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a shift operation (move/rename fields)."""
        result = {}
        
        def process_shift(source: Dict[str, Any], mapping: Dict[str, Any], target: Dict[str, Any]):
            """Recursively process shift mappings."""
            for source_key, target_path in mapping.items():
                if source_key not in source:
                    continue
                
                source_value = source[source_key]
                
                # If target_path is a dict, recurse
                if isinstance(target_path, dict) and isinstance(source_value, dict):
                    process_shift(source_value, target_path, target)
                else:
                    # Set value at target path
                    self._set_nested_value(target, target_path, source_value)
        
        process_shift(data, spec, result)
        return result
    
    def _execute_remove(self, data: Dict[str, Any], spec: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a remove operation (delete fields)."""
        result = deepcopy(data)
        
        def process_remove(target: Dict[str, Any], remove_spec: Dict[str, Any]):
            """Recursively process remove mappings."""
            for key, value in remove_spec.items():
                if key in target:
                    if isinstance(value, dict) and isinstance(target[key], dict):
                        # Recurse into nested object
                        process_remove(target[key], value)
                    else:
                        # Remove the key
                        del target[key]
        
        process_remove(result, spec)
        return result
    
    def _execute_default(self, data: Dict[str, Any], spec: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a default operation (add fields with default values)."""