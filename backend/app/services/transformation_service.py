import json
from typing import Dict, Any, List, Optional
from app.services.llm_service import LLMService
from app.services.validation_service import ValidationService


class TransformationService:
    """Service for executing JSON transformations"""
    
    def __init__(self):
        self.llm_service = LLMService()
        self.validation_service = ValidationService()
    
    async def generate_transformation(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any],
        use_case: str = "general"
    ) -> Dict[str, Any]:
        """
        Generate and execute transformation from input to target JSON
        """
        try:
            # Step 1: Analyze the transformation needed
            analysis = await self.llm_service.analyze_transformation(
                input_json, target_json
            )
            
            # Step 2: Generate JOLT specification
            jolt_spec = await self.llm_service.generate_jolt_spec(
                input_json,
                target_json,
                description=f"Use case: {use_case}"
            )
            
            # Step 3: Apply transformation
            output_json = self.apply_jolt_transformation(input_json, jolt_spec)
            
            # Step 4: Validate output matches target structure
            validation_result = self.validation_service.compare_structures(
                output_json,
                target_json
            )
            
            return {
                "output_json": output_json,
                "jolt_spec": jolt_spec,
                "steps": self._generate_transformation_steps(analysis, jolt_spec),
                "validation": validation_result,
                "confidence": analysis.get("complexity_score", 0.8)
            }
        
        except Exception as e:
            raise Exception(f"Transformation generation failed: {str(e)}")
    
    def apply_jolt_transformation(
        self,
        input_json: Dict[str, Any],
        jolt_spec: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Apply JOLT transformation to input JSON
        For hackathon: Simplified JOLT execution (basic operations)
        """
        try:
            result = {}
            
            for operation in jolt_spec:
                op_type = operation.get("operation")
                spec = operation.get("spec", {})
                
                if op_type == "shift":
                    result = self._apply_shift(input_json, spec, result)
                elif op_type == "default":
                    result = self._apply_default(result, spec)
                elif op_type == "remove":
                    result = self._apply_remove(result, spec)
                elif op_type == "modify-overwrite-beta":
                    result = self._apply_modify(result, spec)
            
            return result if result else input_json
        
        except Exception as e:
            # If JOLT fails, fall back to direct AI transformation
            return self._fallback_transformation(input_json, jolt_spec)
    
    def _apply_shift(
        self,
        source: Dict[str, Any],
        spec: Dict[str, Any],
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply JOLT shift operation"""
        for source_key, target_path in spec.items():
            if source_key in source:
                value = source[source_key]
                
                # Handle nested specs (recursive)
                if isinstance(target_path, dict) and isinstance(value, dict):
                    nested_result = {}
                    result = self._apply_shift(value, target_path, nested_result)
                else:
                    # Simple path mapping
                    self._set_nested_value(result, target_path, value)
        
        return result
    
    def _apply_default(
        self,
        data: Dict[str, Any],
        spec: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply JOLT default operation (add missing fields)"""
        for key, default_value in spec.items():
            if key not in data:
                self._set_nested_value(data, key, default_value)
        return data
    
    def _apply_remove(
        self,
        data: Dict[str, Any],
        spec: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply JOLT remove operation"""
        for key in spec:
            if key in data:
                del data[key]
        return data
    
    def _apply_modify(
        self,
        data: Dict[str, Any],
        spec: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply JOLT modify operation (simplified)"""
        # This would need full JOLT library for complex modifications
        # For hackathon, implement basic transformations
        return data
    
    def _set_nested_value(self, data: Dict[str, Any], path: str, value: Any):
        """Set value in nested dictionary using dot notation path"""
        keys = path.split('.')
        current = data
        
        for i, key in enumerate(keys[:-1]):
            if key not in current:
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value
    
    def _get_nested_value(self, data: Dict[str, Any], path: str) -> Any:
        """Get value from nested dictionary using dot notation path"""
        keys = path.split('.')
        current = data
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        
        return current
    
    def _fallback_transformation(
        self,
        input_json: Dict[str, Any],
        jolt_spec: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Fallback: Direct transformation without JOLT
        Uses simple field mapping
        """
        result = {}
        
        # Extract all shift operations and apply them
        for op in jolt_spec:
            if op.get("operation") == "shift":
                spec = op.get("spec", {})
                result = self._simple_field_mapping(input_json, spec, result)
        
        return result if result else input_json
    
    def _simple_field_mapping(
        self,
        source: Dict[str, Any],
        spec: Dict[str, Any],
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Simple direct field mapping"""
        for src_key, tgt_key in spec.items():
            if src_key in source:
                if isinstance(tgt_key, str):
                    self._set_nested_value(result, tgt_key, source[src_key])
                elif isinstance(tgt_key, dict):
                    # Nested mapping
                    nested = self._simple_field_mapping(
                        source[src_key] if isinstance(source[src_key], dict) else {},
                        tgt_key,
                        {}
                    )
                    result[src_key] = nested
        
        return result
    
    def _generate_transformation_steps(
        self,
        analysis: Dict[str, Any],
        jolt_spec: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate human-readable transformation steps"""
        steps = []
        
        # Add analysis-based steps
        if "structural_changes" in analysis:
            steps.extend([
                f"Structural change: {change}"
                for change in analysis["structural_changes"]
            ])
        
        # Add operation-based steps
        for i, op in enumerate(jolt_spec, 1):
            op_type = op.get("operation", "unknown")
            if op_type == "shift":
                steps.append(f"Step {i}: Restructure and map fields")
            elif op_type == "default":
                steps.append(f"Step {i}: Add default values for missing fields")
            elif op_type == "remove":
                steps.append(f"Step {i}: Remove unnecessary fields")
            elif op_type == "modify-overwrite-beta":
                steps.append(f"Step {i}: Apply value transformations")
        
        return steps
    
    async def transform_with_validation(
        self,
        input_json: Dict[str, Any],
        jolt_spec: List[Dict[str, Any]],
        expected_output: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Apply transformation and validate result
        """
        try:
            # Apply transformation
            output = self.apply_jolt_transformation(input_json, jolt_spec)
            
            # Validate output
            is_valid = self.validation_service.validate_json(output)
            
            result = {
                "output_json": output,
                "valid": is_valid,
                "errors": []
            }
            
            # Compare with expected output if provided
            if expected_output:
                comparison = self.validation_service.compare_structures(
                    output,
                    expected_output
                )
                result["matches_expected"] = comparison.get("match", False)
                result["differences"] = comparison.get("differences", [])
            
            return result
        
        except Exception as e:
            return {
                "output_json": None,
                "valid": False,
                "errors": [str(e)]
            }
    
    def batch_transform(
        self,
        inputs: List[Dict[str, Any]],
        jolt_spec: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Apply same transformation to multiple inputs
        """
        results = []
        
        for input_json in inputs:
            try:
                output = self.apply_jolt_transformation(input_json, jolt_spec)
                results.append({
                    "success": True,
                    "output": output
                })
            except Exception as e:
                results.append({
                    "success": False,
                    "error": str(e)
                })
        
        return results