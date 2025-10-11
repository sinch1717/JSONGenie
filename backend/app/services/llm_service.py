import os
import json
import re
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
from langchain_community.llms import HuggingFaceHub
from app.prompts.jolt_prompts import (
    JOLT_GENERATION_PROMPT,
    TRANSFORMATION_ANALYSIS_PROMPT,
    NATURAL_LANGUAGE_PROMPT
)

load_dotenv()

class LLMService:
    """Service for AI-powered JSON transformation and JOLT generation using Hugging Face via LangChain"""
    
    def __init__(self):
        api_key = os.getenv("HUGGINGFACE_API_KEY")
        if not api_key:
            raise ValueError("HUGGINGFACE_API_KEY not found in environment variables")
        model_name = os.getenv("HUGGINGFACE_MODEL", "tiiuae/falcon-7b-instruct")
        self.temperature = 0.1

        # LangChain Hugging Face wrapper
        self.client = HuggingFaceHub(
            repo_id=model_name,
            model_kwargs={"temperature": self.temperature},
            huggingfacehub_api_token=api_key
        )

    def generate_jolt_spec(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any],
        description: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        prompt = JOLT_GENERATION_PROMPT.format(
            input_json=json.dumps(input_json, indent=2),
            target_json=json.dumps(target_json, indent=2),
            description=description or "No additional description provided"
        )
        response = self.client(prompt)
        return self._extract_json_from_response(response)

    def prompt_to_transformation(
        self,
        input_json: Dict[str, Any],
        prompt: str,
        use_case: str = "general"
    ) -> Dict[str, Any]:
        formatted_prompt = NATURAL_LANGUAGE_PROMPT.format(
            input_json=json.dumps(input_json, indent=2),
            user_prompt=prompt,
            use_case=use_case
        )
        response = self.client(formatted_prompt)
        result = self._extract_json_from_response(response)
        return {
            "output_json": result.get("output_json", {}),
            "jolt_spec": result.get("jolt_spec", []),
            "steps": result.get("steps", [])
        }

    def analyze_transformation(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        prompt = TRANSFORMATION_ANALYSIS_PROMPT.format(
            input_json=json.dumps(input_json, indent=2),
            target_json=json.dumps(target_json, indent=2)
        )
        response = self.client(prompt)
        return self._extract_json_from_response(response)

    def _extract_json_from_response(self, response_text: str) -> Dict[str, Any]:
        """
        Extract JSON from AI response text, handling various formats
        """
        try:
            # First, try to parse the entire response as JSON
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON blocks in the response
        json_patterns = [
            r'```json\s*(\{.*?\})\s*```',  # JSON in code blocks
            r'```\s*(\{.*?\})\s*```',      # JSON in generic code blocks
            r'(\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})',  # Simple JSON object
        ]
        
        for pattern in json_patterns:
            matches = re.findall(pattern, response_text, re.DOTALL)
            for match in matches:
                try:
                    return json.loads(match)
                except json.JSONDecodeError:
                    continue
        
        # If no JSON found, return a default structure
        return {
            "error": "Could not extract valid JSON from response",
            "raw_response": response_text[:200] + "..." if len(response_text) > 200 else response_text
        }
