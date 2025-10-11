"""
JOLT Specification Generator Service
Generates JOLT transformation specs using Ollama LLM
"""
from typing import Dict, List, Optional, Any
import json

from app.utils.logger import get_logger

logger = get_logger(__name__)


class JoltGenerator:
    """
    Generates JOLT specifications with context awareness
    """
    
    def __init__(self):
        """Initialize JOLT Generator"""
        self.ollama = None  # Will be set lazily
        logger.info("Initialized JOLT Generator")
    
    def _get_ollama(self):
        """Lazy load Ollama service to avoid circular imports"""
        if self.ollama is None:
            from app.services.ollama_service import ollama_service
            self.ollama = ollama_service
        return self.ollama
    
    async def generate_spec(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any],
        previous_jolt: Optional[Dict] = None,
        changes: Optional[List[Dict]] = None,
        context: str = ""
    ) -> Dict[str, Any]:
        """
        Generate JOLT specification for transformation
        
        Args:
            input_json: Source JSON structure
            target_json: Target JSON structure
            previous_jolt: Optional previous JOLT spec for context
            changes: Optional list of detected changes
            context: Additional context string
            
        Returns:
            dict: JOLT specification
        """
        try:
            logger.info("Generating JOLT specification")
            
            # Build prompt
            prompt = self._build_adaptive_prompt(
                input_json=input_json,
                target_json=target_json,
                previous_jolt=previous_jolt,
                changes=changes,
                context=context
            )
            
            logger.debug(f"Prompt length: {len(prompt)} chars")
            
            # Get Ollama service
            ollama = self._get_ollama()
            
            # Generate JOLT spec
            response = await ollama.generate(
                prompt=prompt,
                system_message="You are a JOLT transformation expert. Generate valid, efficient JOLT specs. Return ONLY JSON, no explanations.",
                temperature=0.1,
                max_tokens=2000
            )
            
            # Parse response
            jolt_spec = self._parse_jolt_response(response)
            
            logger.info(f"Generated JOLT spec with {len(jolt_spec)} operations")
            
            return {"spec": jolt_spec, "operations_count": len(jolt_spec)}
            
        except Exception as e:
            logger.error(f"Error generating JOLT spec: {str(e)}")
            # Return fallback spec
            return {
                "spec": self._generate_fallback_jolt(),
                "operations_count": 1,
                "error": str(e)
            }
    
    async def generate(
        self,
        input_json: Dict,
        target_json: Dict,
        previous_jolt: Optional[Dict] = None,
        changes: Optional[List[Dict]] = None,
        context: str = ""
    ) -> List[Dict]:
        """
        Generate JOLT spec with optional context from previous version
        (Alternative method name for compatibility)
        
        This is adaptive transformation - uses previous JOLT as context
        """
        result = await self.generate_spec(
            input_json=input_json,
            target_json=target_json,
            previous_jolt=previous_jolt,
            changes=changes,
            context=context
        )
        
        return result.get("spec", [])
    
    def _build_adaptive_prompt(
        self,
        input_json: Dict,
        target_json: Dict,
        previous_jolt: Optional[Dict],
        changes: Optional[List[Dict]],
        context: str
    ) -> str:
        """
        Build intelligent prompt that includes previous JOLT for context
        """
        
        if previous_jolt and changes:
            # Adaptive update mode
            prompt = f"""You are updating an existing JOLT transformation specification.

CONTEXT: {context}

PREVIOUS JOLT SPEC (Working Version):
{json.dumps(previous_jolt, indent=2)}

TARGET JSON CHANGES DETECTED:
{self._format_changes(changes)}

NEW TARGET JSON:
{json.dumps(target_json, indent=2)}

INPUT JSON (Source):
{json.dumps(input_json, indent=2)}

INSTRUCTIONS:
1. Preserve all existing working mappings from the previous JOLT
2. Update ONLY the mappings affected by the detected changes
3. Add new mappings for added fields
4. Remove mappings for deleted fields
5. Update mappings for renamed/modified fields
6. Maintain transformation logic consistency

Generate the COMPLETE updated JOLT specification as a JSON array.
Return ONLY the JSON array, no explanations or markdown.

Example format:
[
  {{
    "operation": "shift",
    "spec": {{
      "inputField": "targetField",
      "nested": {{
        "field": "target.nested.field"
      }}
    }}
  }}
]
"""
        else:
            # Initial generation mode
            prompt = f"""Generate a JOLT transformation specification.

CONTEXT: {context if context else "No additional context"}

INPUT JSON (Source):
{json.dumps(input_json, indent=2)}

TARGET JSON (Desired Output):
{json.dumps(target_json, indent=2)}

INSTRUCTIONS:
1. Map all input fields to corresponding target fields
2. Handle nested structures correctly
3. Preserve data types
4. Use efficient JOLT operations (prefer 'shift' over multiple operations)
5. For fintech data, be careful with amounts, dates, and identifiers

Generate the JOLT specification as a JSON array.
Return ONLY the JSON array, no explanations.

Example format:
[
  {{
    "operation": "shift",
    "spec": {{
      "sourceField": "targetField"
    }}
  }}
]
"""
        
        return prompt
    
    def _format_changes(self, changes: List[Dict]) -> str:
        """Format changes into readable text for prompt"""
        
        if not changes:
            return "  No specific changes listed"
        
        formatted = []
        for change in changes:
            change_type = change.get('type', 'unknown')
            field = change.get('field', 'unknown')
            
            if change_type == 'field_added':
                formatted.append(f"  • Added: {field}")
            elif change_type == 'field_removed':
                formatted.append(f"  • Removed: {field}")
            elif change_type == 'field_renamed':
                old_name = change.get('old_name', '')
                formatted.append(f"  • Renamed: {old_name} → {field}")
            elif change_type == 'type_changed':
                old_type = change.get('old_type', '')
                new_type = change.get('new_type', '')
                formatted.append(f"  • Type changed: {field} ({old_type} → {new_type})")
            elif change_type == 'value_changed':
                formatted.append(f"  • Value modified: {field}")
            else:
                formatted.append(f"  • Modified: {field}")
        
        return "\n".join(formatted)
    
    def _parse_jolt_response(self, response: str) -> List[Dict]:
        """Parse JOLT spec from LLM response"""
        
        try:
            # Try direct JSON parse
            parsed = json.loads(response)
            
            # Ensure it's a list
            if isinstance(parsed, dict):
                return [parsed]
            elif isinstance(parsed, list):
                return parsed
            else:
                logger.warning(f"Unexpected JOLT format: {type(parsed)}")
                return self._generate_fallback_jolt()
                
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON directly, trying extraction")
            
            # Try extracting from markdown code block
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
                try:
                    parsed = json.loads(json_str)
                    return parsed if isinstance(parsed, list) else [parsed]
                except json.JSONDecodeError:
                    pass
            
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
                try:
                    parsed = json.loads(json_str)
                    return parsed if isinstance(parsed, list) else [parsed]
                except json.JSONDecodeError:
                    pass
            
            # Try finding JSON array
            array_start = response.find("[")
            array_end = response.rfind("]") + 1
            if array_start != -1 and array_end > array_start:
                json_str = response[array_start:array_end]
                try:
                    parsed = json.loads(json_str)
                    return parsed if isinstance(parsed, list) else [parsed]
                except json.JSONDecodeError:
                    pass
            
            # Try finding JSON object
            obj_start = response.find("{")
            obj_end = response.rfind("}") + 1
            if obj_start != -1 and obj_end > obj_start:
                json_str = response[obj_start:obj_end]
                try:
                    parsed = json.loads(json_str)
                    return [parsed] if isinstance(parsed, dict) else self._generate_fallback_jolt()
                except json.JSONDecodeError:
                    pass
            
            logger.error("Failed to parse JOLT from response, using fallback")
            logger.debug(f"Response was: {response[:500]}")
            return self._generate_fallback_jolt()
    
    def _generate_fallback_jolt(self) -> List[Dict]:
        """Generate simple fallback JOLT if parsing fails"""
        logger.warning("Using fallback pass-through JOLT spec")
        return [{
            "operation": "shift",
            "spec": {
                "*": "&"  # Pass-through transformation
            }
        }]
    
    async def validate_spec(
        self,
        jolt_spec: List[Dict],
        input_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate a JOLT specification
        
        Args:
            jolt_spec: JOLT specification to validate
            input_json: Sample input for testing
            
        Returns:
            dict: Validation results
        """
        try:
            errors = []
            warnings = []
            
            # Check if spec is a list
            if not isinstance(jolt_spec, list):
                errors.append("JOLT spec must be a list of operations")
                return {
                    "is_valid": False,
                    "errors": errors,
                    "warnings": warnings
                }
            
            # Validate each operation
            for i, operation in enumerate(jolt_spec):
                if not isinstance(operation, dict):
                    errors.append(f"Operation {i} is not a dictionary")
                    continue
                
                # Check for required 'operation' field
                if "operation" not in operation:
                    errors.append(f"Operation {i} missing 'operation' field")
                
                # Check for 'spec' field
                if "spec" not in operation:
                    warnings.append(f"Operation {i} missing 'spec' field")
                
                # Validate operation type
                valid_operations = ["shift", "default", "remove", "sort", "cardinality", "modify-overwrite-beta", "modify-default-beta"]
                op_type = operation.get("operation", "")
                if op_type not in valid_operations:
                    warnings.append(f"Operation {i} has unknown type: {op_type}")
            
            is_valid = len(errors) == 0
            
            return {
                "is_valid": is_valid,
                "errors": errors,
                "warnings": warnings,
                "operations_count": len(jolt_spec)
            }
            
        except Exception as e:
            logger.error(f"Error validating JOLT spec: {str(e)}")
            return {
                "is_valid": False,
                "errors": [str(e)],
                "warnings": []
            }


# Global singleton instance
jolt_generator = JoltGenerator()