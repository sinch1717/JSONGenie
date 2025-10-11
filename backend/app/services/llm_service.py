import os
import json
from typing import Dict, Any, List, Optional
from openai import AsyncOpenAI
from app.prompts.jolt_prompts import (
    JOLT_GENERATION_PROMPT,
    TRANSFORMATION_ANALYSIS_PROMPT,
    NATURAL_LANGUAGE_PROMPT
)


class LLMService:
    """Service for AI-powered JSON transformation and JOLT generation"""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = "gpt-4"  # or "gpt-3.5-turbo" for faster/cheaper responses
        self.temperature = 0.1  # Low temperature for consistent outputs
    
    async def generate_jolt_spec(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any],
        description: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate JOLT transformation specification from input/output pair
        """
        try:
            # Format the prompt
            prompt = JOLT_GENERATION_PROMPT.format(
                input_json=json.dumps(input_json, indent=2),
                target_json=json.dumps(target_json, indent=2),
                description=description or "No additional description provided"
            )
            
            # Call OpenAI API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert in JOLT JSON transformations for fintech systems. Generate accurate, efficient JOLT specifications."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=2000
            )
            
            # Extract and parse the JOLT spec
            content = response.choices[0].message.content
            jolt_spec = self._extract_json_from_response(content)
            
            return jolt_spec
        
        except Exception as e:
            raise Exception(f"Error generating JOLT spec: {str(e)}")
    
    async def prompt_to_transformation(
        self,
        input_json: Dict[str, Any],
        prompt: str,
        use_case: str = "general"
    ) -> Dict[str, Any]:
        """
        Convert natural language prompt to JSON transformation
        """
        try:
            # Format the prompt with context
            formatted_prompt = NATURAL_LANGUAGE_PROMPT.format(
                input_json=json.dumps(input_json, indent=2),
                user_prompt=prompt,
                use_case=use_case
            )
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a fintech data transformation expert. Convert natural language requirements into accurate JSON transformations."
                    },
                    {
                        "role": "user",
                        "content": formatted_prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content
            result = self._extract_json_from_response(content)
            
            return {
                "output_json": result.get("output_json", {}),
                "jolt_spec": result.get("jolt_spec", []),
                "steps": result.get("steps", [])
            }
        
        except Exception as e:
            raise Exception(f"Error processing natural language prompt: {str(e)}")
    
    async def analyze_transformation(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze the transformation between input and target JSON
        Returns field mappings, transformation logic, and insights
        """
        try:
            prompt = TRANSFORMATION_ANALYSIS_PROMPT.format(
                input_json=json.dumps(input_json, indent=2),
                target_json=json.dumps(target_json, indent=2)
            )
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a data mapping analyst. Analyze JSON structure differences and provide detailed transformation insights."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=1500
            )
            
            content = response.choices[0].message.content
            analysis = self._extract_json_from_response(content)
            
            return analysis
        
        except Exception as e:
            raise Exception(f"Error analyzing transformation: {str(e)}")
    
    async def generate_with_context(
        self,
        input_json: Dict[str, Any],
        target_json: Optional[Dict[str, Any]],
        use_case: str,
        additional_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate transformation with fintech use-case specific context
        """
        # Build context based on use case
        context_map = {
            "kyc": "This is a KYC (Know Your Customer) data transformation. Focus on identity verification fields, addresses, and document mappings.",
            "loan": "This is a loan application transformation. Focus on applicant details, loan amounts, tenure, and interest rates.",
            "transaction": "This is a payment transaction transformation. Focus on transaction IDs, amounts, account numbers, and status codes.",
            "payment": "This is a payment data transformation. Ensure proper handling of currency, amounts, and payment method details."
        }
        
        use_case_context = context_map.get(use_case, "This is a general JSON transformation.")
        
        full_context = f"{use_case_context}\n{additional_context or ''}"
        
        # If target is provided, generate JOLT spec
        if target_json:
            jolt_spec = await self.generate_jolt_spec(input_json, target_json, full_context)
            return {
                "jolt_spec": jolt_spec,
                "output_json": target_json,
                "steps": self._extract_transformation_steps(jolt_spec)
            }
        else:
            # Generate transformation from context alone
            return await self.prompt_to_transformation(input_json, full_context, use_case)
    
    def _extract_json_from_response(self, content: str) -> Any:
        """
        Extract JSON from LLM response (handles markdown code blocks)
        """
        try:
            # Try to parse directly
            return json.loads(content)
        except json.JSONDecodeError:
            # Try to extract from markdown code block
            if "```json" in content:
                start = content.find("```json") + 7
                end = content.find("```", start)
                json_str = content[start:end].strip()
                return json.loads(json_str)
            elif "```" in content:
                start = content.find("```") + 3
                end = content.find("```", start)
                json_str = content[start:end].strip()
                return json.loads(json_str)
            else:
                # Try to find JSON object in text
                start = content.find("{")
                end = content.rfind("}") + 1
                if start != -1 and end > start:
                    json_str = content[start:end]
                    return json.loads(json_str)
                
                # Try to find JSON array
                start = content.find("[")
                end = content.rfind("]") + 1
                if start != -1 and end > start:
                    json_str = content[start:end]
                    return json.loads(json_str)
            
            raise ValueError("Could not extract valid JSON from response")
    
    def _extract_transformation_steps(self, jolt_spec: List[Dict[str, Any]]) -> List[str]:
        """
        Generate human-readable transformation steps from JOLT spec
        """
        steps = []
        for i, operation in enumerate(jolt_spec, 1):
            op_type = operation.get("operation", "unknown")
            steps.append(f"Step {i}: Apply {op_type} operation")
            
            if op_type == "shift":
                steps.append(f"  - Restructure and map fields according to specification")
            elif op_type == "default":
                steps.append(f"  - Set default values for missing fields")
            elif op_type == "remove":
                steps.append(f"  - Remove unnecessary fields")
            elif op_type == "modify-overwrite-beta":
                steps.append(f"  - Modify field values with transformations")
        
        return steps
    
    async def validate_jolt_spec(
        self,
        jolt_spec: List[Dict[str, Any]],
        input_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate JOLT spec using AI (quick check for common issues)
        """
        try:
            prompt = f"""
Validate this JOLT specification for potential issues:

JOLT Spec:
{json.dumps(jolt_spec, indent=2)}

Input JSON:
{json.dumps(input_json, indent=2)}

Check for:
1. Syntax errors
2. Invalid operations
3. Potential runtime errors
4. Missing required fields

Return JSON: {{"valid": true/false, "issues": [], "suggestions": []}}
"""
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a JOLT specification validator."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            content = response.choices[0].message.content
            return self._extract_json_from_response(content)
        
        except Exception as e:
            return {
                "valid": False,
                "issues": [str(e)],
                "suggestions": []
            }