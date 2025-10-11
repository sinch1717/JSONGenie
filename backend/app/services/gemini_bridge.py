import httpx
from typing import Dict, Any, Optional
from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

class GeminiBridgeClient:
    """Client for communicating with Gemini Bridge Express service"""
    
    def __init__(self):
        self.base_url = settings.GEMINI_BRIDGE_URL
        self.timeout = 30.0
    
    async def analyze_json(
        self,
        input_json: Dict[str, Any],
        target_json: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze JSON structure using Gemini
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/gemini/analyze-json",
                    json={
                        "input_json": input_json,
                        "target_json": target_json
                    }
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Gemini bridge request failed: {e}")
            raise Exception(f"Failed to analyze JSON: {str(e)}")
    
    async def explain_mapping(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any],
        jolt_spec: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Get natural language explanation of field mapping
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/gemini/explain-mapping",
                    json={
                        "input_json": input_json,
                        "target_json": target_json,
                        "jolt_spec": jolt_spec
                    }
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Gemini bridge request failed: {e}")
            raise Exception(f"Failed to explain mapping: {str(e)}")
    
    async def suggest_improvements(
        self,
        jolt_spec: list,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Get improvement suggestions for JOLT spec
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/gemini/suggest-improvements",
                    json={
                        "jolt_spec": jolt_spec,
                        "context": context or {}
                    }
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Gemini bridge request failed: {e}")
            raise Exception(f"Failed to get suggestions: {str(e)}")
    
    async def validate_transformation(
        self,
        input_json: Dict[str, Any],
        output_json: Dict[str, Any],
        expected_output: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate transformation output using Gemini
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/gemini/validate-transformation",
                    json={
                        "input_json": input_json,
                        "output_json": output_json,
                        "expected_output": expected_output
                    }
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Gemini bridge request failed: {e}")
            raise Exception(f"Failed to validate transformation: {str(e)}")
    
    async def describe_jolt(self, jolt_spec: list) -> Dict[str, Any]:
        """
        Get natural language description of JOLT spec
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/gemini/describe-jolt",
                    json={
                        "jolt_spec": jolt_spec
                    }
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Gemini bridge request failed: {e}")
            raise Exception(f"Failed to describe JOLT: {str(e)}")
    
    async def health_check(self) -> bool:
        """
        Check if Gemini bridge is healthy
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/health")
                return response.status_code == 200
        except:
            return False

    async def check_availability(self) -> bool:
        """
        Alias for health_check to match FastAPI startup usage
        """
        return await self.health_check()

# Singleton instance
gemini_bridge = GeminiBridgeClient()