import asyncio
import aiohttp
import json
from typing import Dict, Any, Optional, AsyncIterator
from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class OllamaService:
    """Service for interacting with Ollama LLM"""
    
    def __init__(self):
        self.host = settings.OLLAMA_HOST
        self.model = settings.OLLAMA_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT
    
    async def check_availability(self) -> bool:
        """Check if Ollama service is available"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.host}/api/tags",
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    return response.status == 200
        except Exception as e:
            logger.error(f"Ollama availability check failed: {str(e)}")
            return False
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        stream: bool = False,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate a response from Ollama"""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature,
                **kwargs
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.host}/api/generate",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    if stream:
                        return await self._handle_stream(response)
                    else:
                        result = await response.json()
                        return result
        except asyncio.TimeoutError:
            logger.error(f"Ollama request timed out after {self.timeout}s")
            raise Exception("LLM request timed out")
        except Exception as e:
            logger.error(f"Ollama generation error: {str(e)}")
            raise Exception(f"Failed to generate response: {str(e)}")
    
    async def _handle_stream(self, response) -> AsyncIterator[str]:
        """Handle streaming response from Ollama"""
        async for line in response.content:
            if line:
                try:
                    data = json.loads(line)
                    if "response" in data:
                        yield data["response"]
                except json.JSONDecodeError:
                    continue
    
    async def generate_jolt_spec(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate JOLT specification from input and target JSON"""
        from app.prompts.jolt_prompts import get_jolt_generation_prompt
        
        prompt = get_jolt_generation_prompt(input_json, target_json)
        
        system_prompt = """You are an expert in JOLT JSON transformations. 
Generate valid JOLT specifications that accurately transform the input JSON to match the target JSON.
Return ONLY valid JSON without any explanation or markdown formatting."""
        
        logger.info("Generating JOLT spec with Ollama...")
        
        result = await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.3,
            num_predict=2000
        )
        
        # Extract and parse the JOLT spec from response
        response_text = result.get("response", "")
        
        try:
            # Try to extract JSON from the response
            jolt_spec = self._extract_json(response_text)
            logger.info("Successfully generated JOLT spec")
            return jolt_spec
        except Exception as e:
            logger.error(f"Failed to parse JOLT spec: {str(e)}")
            raise Exception(f"Invalid JOLT specification generated: {str(e)}")
    
    async def analyze_transformation(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any]
    ) -> str:
        """Analyze the transformation between input and target JSON"""
        from app.prompts.analysis_prompts import get_analysis_prompt
        
        prompt = get_analysis_prompt(input_json, target_json)
        
        system_prompt = """You are a JSON transformation expert. 
Analyze the structural differences and provide clear insights."""
        
        result = await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.5
        )
        
        return result.get("response", "")
    
    def _extract_json(self, text: str) -> Dict[str, Any]:
        """Extract JSON from text response"""
        # Remove markdown code blocks if present
        text = text.strip()
        
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        
        # Find JSON array or object
        start_idx = -1
        for i, char in enumerate(text):
            if char in ['{', '[']:
                start_idx = i
                break
        
        if start_idx == -1:
            raise ValueError("No JSON found in response")
        
        # Extract from first { or [ to the end
        json_text = text[start_idx:].strip()
        
        # Try to parse
        try:
            return json.loads(json_text)
        except json.JSONDecodeError as e:
            # Try to find matching closing bracket
            bracket_count = 0
            end_idx = -1
            start_char = json_text[0]
            end_char = '}' if start_char == '{' else ']'
            
            for i, char in enumerate(json_text):
                if char == start_char:
                    bracket_count += 1
                elif char == end_char:
                    bracket_count -= 1
                    if bracket_count == 0:
                        end_idx = i + 1
                        break
            
            if end_idx > 0:
                return json.loads(json_text[:end_idx])
            
            raise e


# Global Ollama service instance
ollama_service = OllamaService()