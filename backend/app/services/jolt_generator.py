from typing import Dict, List, Optional, Any
from app.services.ollama_service import OllamaService
from app.utils.logger import get_logger
import json

logger = get_logger(__name__)

class JoltGenerator:
    """
    Generates JOLT specifications with context awareness
    """
    
    def __init__(self, ollama_service: OllamaService):
        self.ollama = ollama_service
    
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
        
        This is adaptive transformation - uses previous JOLT as context
        """
        
        # Build enhanced prompt with context
        prompt = self._build_adaptive_prompt(
            input_json=input_json,
            target_json=target_json,
            previous_jolt=previous_jolt,
            changes=changes,
            context=context
        )
        
        logger.info("🔮 Generating JOLT spec with Ollama...")
        logger.debug(f"Prompt length: {len(prompt)} chars")
        
        # Call Ollama
        response = await self.ollama.generate(
            prompt=prompt,
            system_message="You are a JOLT transformation expert. Generate valid, efficient JOLT specs. Return ONLY JSON, no explanations.",
            temperature=0.1,
            max_tokens=2000
        )
        
        # Parse response
        jolt_spec = self._parse_jolt_response(response)
        
        logger.info(f"✅ Generated JOLT with {len(jolt_spec)} operations")
        
        return jolt_spec
    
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

CONTEXT: {context}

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

[
  {{
    "operation": "shift",
    "spec": {{...}}
  }}
]
"""
        
        return prompt
    
    def _format_changes(self, changes: List[Dict]) -> str:
        """Format changes into readable text for prompt"""
        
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
            else:
                formatted.append(f"  • Modified: {field}")
        
        return "\n".join(formatted) if formatted else "  No specific changes listed"
    
    def _parse_jolt_response(self, response: str) -> List[Dict]:
        """Parse JOLT spec from LLM response"""
        
        try:
            # Try direct JSON parse
            return json.loads(response)
        except json.JSONDecodeError:
            # Try extracting from markdown code block
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
                return json.loads(json_str)
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
                return json.loads(json_str)
            else:
                # Try finding JSON array
                array_start = response.find("[")
                array_end = response.rfind("]") + 1
                if array_start != -1 and array_end > array_start:
                    json_str = response[array_start:array_end]
                    return json.loads(json_str)
            
            logger.error("Failed to parse JOLT from response")
            # Return fallback simple JOLT
            return self._generate_fallback_jolt()
        
    def _generate_fallback_jolt(self) -> List[Dict]:
        """Generate simple fallback JOLT if parsing fails"""
        return [{
            "operation": "shift",
            "spec": {
                "*": "&"  # Pass-through transformation
            }
        }]