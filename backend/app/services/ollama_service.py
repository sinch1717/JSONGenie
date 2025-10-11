"""
Ollama Service - Local LLM Interface
Handles all Ollama LLM operations for JSON transformation and JOLT generation
"""
import httpx
import json
from typing import Dict, Any, List, Optional, AsyncGenerator
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class OllamaService:
    """
    Service for interacting with Ollama local LLM
    """
    
    def __init__(self, host: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize Ollama service
        
        Args:
            host: Ollama host URL
            model: Default model to use
        """
        self.host = host or settings.OLLAMA_URL
        self.model = model or settings.OLLAMA_MODEL
        self.timeout = 120  # 2 minutes timeout for LLM operations
        self.client = None
        
        logger.info(f"Initialized Ollama Service: {self.host}, model: {self.model}")
    
    def _get_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client"""
        if self.client is None:
            self.client = httpx.AsyncClient(
                base_url=self.host,
                timeout=self.timeout
            )
        return self.client
    
    async def close(self):
        """Close HTTP client"""
        if self.client:
            await self.client.aclose()
            self.client = None
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def check_availability(self) -> bool:
        """
        Check if Ollama service is available
        
        Returns:
            bool: True if service is reachable
        """
        try:
            client = self._get_client()
            response = await client.get("/api/tags", timeout=5.0)
            
            if response.status_code == 200:
                models = response.json().get("models", [])
                logger.info(f"Ollama available with {len(models)} models")
                return True
            else:
                logger.warning(f"Ollama returned status: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Ollama unavailable: {str(e)}")
            return False
    
    async def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        stream: bool = False
    ) -> str:
        """
        Generate text completion using Ollama
        
        Args:
            prompt: Input prompt
            system_message: Optional system message
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream response
            
        Returns:
            str: Generated text
        """
        try:
            client = self._get_client()
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": stream,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }
            
            if system_message:
                payload["system"] = system_message
            
            logger.debug(f"Sending request to Ollama: {len(prompt)} chars")
            
            response = await client.post("/api/generate", json=payload)
            response.raise_for_status()
            
            result = response.json()
            generated_text = result.get("response", "")
            
            logger.info(f"Generated {len(generated_text)} chars")
            return generated_text
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama HTTP error: {e.response.status_code}")
            raise
        except Exception as e:
            logger.error(f"Error generating with Ollama: {str(e)}")
            raise
    
    async def generate_stream(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> AsyncGenerator[str, None]:
        """
        Generate streaming text completion
        
        Args:
            prompt: Input prompt
            system_message: Optional system message
            temperature: Sampling temperature
            max_tokens: Maximum tokens
            
        Yields:
            str: Chunks of generated text
        """
        try:
            client = self._get_client()
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }
            
            if system_message:
                payload["system"] = system_message
            
            async with client.stream("POST", "/api/generate", json=payload) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if line:
                        try:
                            chunk = json.loads(line)
                            if "response" in chunk:
                                yield chunk["response"]
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            logger.error(f"Error in streaming generation: {str(e)}")
            raise
    
    async def transform_json(
        self,
        input_data: Dict[str, Any],
        target_structure: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Transform input JSON to match target structure
        
        Args:
            input_data: Input JSON data
            target_structure: Target JSON structure
            context: Optional context from Gemini analysis
            
        Returns:
            dict: Transformed JSON
        """
        try:
            prompt = self._build_transformation_prompt(
                input_data,
                target_structure,
                context
            )
            
            system_message = (
                "You are a JSON transformation expert. "
                "Transform the input JSON to match the target structure. "
                "Return ONLY valid JSON, no explanations or markdown."
            )
            
            logger.info("Generating JSON transformation with Ollama")
            response = await self.generate(
                prompt=prompt,
                system_message=system_message,
                temperature=0.1,
                max_tokens=3000
            )
            
            # Parse the response
            transformed = self._parse_json_response(response)
            
            logger.info("Successfully transformed JSON")
            return transformed
            
        except Exception as e:
            logger.error(f"JSON transformation error: {str(e)}")
            raise
    
    async def generate_jolt_spec(
        self,
        input_data: Dict[str, Any],
        target_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Generate JOLT specification
        
        Args:
            input_data: Input JSON structure
            target_data: Target JSON structure
            
        Returns:
            list: JOLT specification
        """
        try:
            prompt = self._build_jolt_prompt(input_data, target_data)
            
            system_message = (
                "You are a JOLT transformation expert. "
                "Generate a valid JOLT specification as a JSON array. "
                "Return ONLY the JSON array, no explanations."
            )
            
            logger.info("Generating JOLT spec with Ollama")
            response = await self.generate(
                prompt=prompt,
                system_message=system_message,
                temperature=0.1,
                max_tokens=2000
            )
            
            # Parse the response
            jolt_spec = self._parse_json_response(response)
            
            # Ensure it's a list
            if isinstance(jolt_spec, dict):
                jolt_spec = [jolt_spec]
            
            logger.info(f"Generated JOLT spec with {len(jolt_spec)} operations")
            return jolt_spec
            
        except Exception as e:
            logger.error(f"JOLT generation error: {str(e)}")
            # Return fallback spec
            return [{
                "operation": "shift",
                "spec": {"*": "&"}
            }]
    
    def _build_transformation_prompt(
        self,
        input_data: Dict[str, Any],
        target_structure: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> str:
        """Build prompt for JSON transformation"""
        
        context_text = ""
        if context:
            summary = context.get("summary", "")
            if summary:
                context_text = f"\n\nContext: {summary}"
        
        prompt = f"""Transform the following INPUT JSON to match the TARGET structure.

INPUT JSON:
{json.dumps(input_data, indent=2)}

TARGET STRUCTURE:
{json.dumps(target_structure, indent=2)}
{context_text}

Instructions:
1. Map all relevant fields from input to target
2. Preserve data types
3. Handle nested structures correctly
4. Use appropriate default values for missing fields
5. Maintain data integrity

Return the transformed JSON (only the JSON, no other text):"""
        
        return prompt
    
    def _build_jolt_prompt(
        self,
        input_data: Dict[str, Any],
        target_data: Dict[str, Any]
    ) -> str:
        """Build prompt for JOLT spec generation"""
        
        prompt = f"""Generate a JOLT transformation specification to transform INPUT to OUTPUT.

INPUT JSON:
{json.dumps(input_data, indent=2)}

OUTPUT JSON:
{json.dumps(target_data, indent=2)}

Instructions:
1. Create a JOLT spec as a JSON array
2. Use 'shift' operation for field mapping
3. Use 'default' for default values
4. Handle nested structures
5. Be efficient and clear

Return ONLY the JOLT specification as a JSON array:
[
  {{
    "operation": "shift",
    "spec": {{...}}
  }}
]"""
        
        return prompt
    
    def _parse_json_response(self, response: str) -> Any:
        """Parse JSON from LLM response"""
        try:
            # Try direct JSON parse
            return json.loads(response)
        except json.JSONDecodeError:
            # Try to extract from markdown code blocks
            if "```json" in response:
                start = response.find("```json") + 7
                end = response.find("```", start)
                json_str = response[start:end].strip()
                return json.loads(json_str)
            
            elif "```" in response:
                start = response.find("```") + 3
                end = response.find("```", start)
                json_str = response[start:end].strip()
                return json.loads(json_str)
            
            # Try to find JSON object or array
            for start_char, end_char in [("{", "}"), ("[", "]")]:
                start_idx = response.find(start_char)
                end_idx = response.rfind(end_char)
                
                if start_idx != -1 and end_idx > start_idx:
                    json_str = response[start_idx:end_idx + 1]
                    try:
                        return json.loads(json_str)
                    except json.JSONDecodeError:
                        continue
            
            # If all fails, raise error
            logger.error(f"Could not parse JSON from response: {response[:200]}")
            raise ValueError("Could not extract valid JSON from response")
    
    async def list_models(self) -> List[Dict[str, Any]]:
        """
        List available Ollama models
        
        Returns:
            list: Available models
        """
        try:
            client = self._get_client()
            response = await client.get("/api/tags")
            response.raise_for_status()
            
            data = response.json()
            models = data.get("models", [])
            
            return models
            
        except Exception as e:
            logger.error(f"Error listing models: {str(e)}")
            return []
    
    async def pull_model(self, model_name: str) -> bool:
        """
        Pull a model from Ollama registry
        
        Args:
            model_name: Name of model to pull
            
        Returns:
            bool: True if successful
        """
        try:
            client = self._get_client()
            
            payload = {"name": model_name}
            
            logger.info(f"Pulling model: {model_name}")
            response = await client.post("/api/pull", json=payload)
            response.raise_for_status()
            
            logger.info(f"Successfully pulled model: {model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error pulling model: {str(e)}")
            return False


# Global singleton instance
ollama_service = OllamaService()


# Cleanup function
async def cleanup_ollama_service():
    """Close Ollama service on shutdown"""
    await ollama_service.close()
    logger.info("Ollama service closed")