"""
Gemini Bridge Service - Python client for Express.js Gemini API
Communicates with the Express middleware for Gemini AI operations
"""
import httpx
from typing import Dict, Any, Optional, List
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class GeminiBridge:
    """
    Client for communicating with Express.js Gemini Bridge service
    """
    
    def __init__(self, base_url: Optional[str] = None, timeout: int = 60):
        """
        Initialize Gemini Bridge client
        
        Args:
            base_url: Base URL of Express Gemini service
            timeout: Request timeout in seconds
        """
        self.base_url = base_url or settings.GEMINI_BRIDGE_URL
        self.timeout = timeout
        self.client = None
        logger.info(f"Initialized Gemini Bridge client: {self.base_url}")
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client"""
        if self.client is None:
            self.client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
        return self.client
    
    async def close(self):
        """Close the HTTP client"""
        if self.client:
            await self.client.aclose()
            self.client = None
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def check_availability(self) -> bool:
        """
        Check if Gemini Bridge service is available
        
        Returns:
            bool: True if service is reachable
        """
        try:
            client = await self._get_client()
            response = await client.get("/health", timeout=5.0)
            
            if response.status_code == 200:
                logger.info("Gemini Bridge is available")
                return True
            else:
                logger.warning(f"Gemini Bridge health check failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Gemini Bridge unavailable: {str(e)}")
            return False
    
    async def analyze_json_structure(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any],
        jolt_spec: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze JSON transformation using Gemini
        
        Args:
            input_json: Input JSON data
            target_json: Target JSON structure
            jolt_spec: Optional JOLT specification
            
        Returns:
            dict: Analysis results with summary, mappings, issues, suggestions
        """
        try:
            client = await self._get_client()
            
            payload = {
                "input": input_json,
                "target": target_json
            }
            
            if jolt_spec:
                payload["jolt_spec"] = jolt_spec
            
            logger.info("Requesting JSON analysis from Gemini Bridge")
            response = await client.post("/gemini/analyze-json", json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("success"):
                logger.info("JSON analysis completed successfully")
                return result.get("analysis", {})
            else:
                logger.error(f"Gemini analysis failed: {result.get('error')}")
                return {}
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error during analysis: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Error analyzing JSON structure: {str(e)}")
            raise
    
    async def explain_mapping(
        self,
        jolt_spec: Dict[str, Any],
        input_path: Optional[str] = None,
        output_path: Optional[str] = None
    ) -> str:
        """
        Get explanation for a specific JOLT mapping
        
        Args:
            jolt_spec: JOLT specification
            input_path: Optional input JSON path
            output_path: Optional output JSON path
            
        Returns:
            str: Natural language explanation
        """
        try:
            client = await self._get_client()
            
            payload = {"jolt_spec": jolt_spec}
            
            if input_path:
                payload["input_path"] = input_path
            if output_path:
                payload["output_path"] = output_path
            
            logger.info("Requesting mapping explanation from Gemini Bridge")
            response = await client.post("/gemini/explain-mapping", json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("success"):
                return result.get("explanation", "")
            else:
                logger.error(f"Mapping explanation failed: {result.get('error')}")
                return ""
                
        except Exception as e:
            logger.error(f"Error explaining mapping: {str(e)}")
            raise
    
    async def suggest_transformations(
        self,
        input_json: Dict[str, Any],
        description: str
    ) -> Dict[str, Any]:
        """
        Get transformation suggestions based on description
        
        Args:
            input_json: Input JSON data
            description: Natural language description of desired transformation
            
        Returns:
            dict: Suggestions with target, jolt_spec, alternatives, notes
        """
        try:
            client = await self._get_client()
            
            payload = {
                "input": input_json,
                "description": description
            }
            
            logger.info("Requesting transformation suggestions from Gemini Bridge")
            response = await client.post("/gemini/suggest-transformations", json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("success"):
                return result.get("suggestions", {})
            else:
                logger.error(f"Transformation suggestions failed: {result.get('error')}")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting transformation suggestions: {str(e)}")
            raise
    
    async def compare_transformations(
        self,
        spec1: Dict[str, Any],
        spec2: Dict[str, Any],
        test_input: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compare two JOLT specifications
        
        Args:
            spec1: First JOLT specification
            spec2: Second JOLT specification
            test_input: Optional test input for comparison
            
        Returns:
            dict: Comparison with differences, performance, recommendation, issues
        """
        try:
            client = await self._get_client()
            
            payload = {
                "spec1": spec1,
                "spec2": spec2
            }
            
            if test_input:
                payload["input"] = test_input
            
            logger.info("Requesting transformation comparison from Gemini Bridge")
            response = await client.post("/gemini/compare-transformations", json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("success"):
                return result.get("comparison", {})
            else:
                logger.error(f"Transformation comparison failed: {result.get('error')}")
                return {}
                
        except Exception as e:
            logger.error(f"Error comparing transformations: {str(e)}")
            raise
    
    async def generate_test_cases(
        self,
        jolt_spec: Dict[str, Any],
        input_schema: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate test cases for JOLT transformation
        
        Args:
            jolt_spec: JOLT specification
            input_schema: Optional input JSON schema
            
        Returns:
            dict: Test cases with happy_path, edge_cases, error_cases, performance_tests
        """
        try:
            client = await self._get_client()
            
            payload = {"jolt_spec": jolt_spec}
            
            if input_schema:
                payload["input_schema"] = input_schema
            
            logger.info("Requesting test case generation from Gemini Bridge")
            response = await client.post("/gemini/generate-tests", json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("success"):
                return result.get("tests", {})
            else:
                logger.error(f"Test generation failed: {result.get('error')}")
                return {}
                
        except Exception as e:
            logger.error(f"Error generating test cases: {str(e)}")
            raise
    
    async def explain_differences(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any]
    ) -> str:
        """
        Get explanation of differences between input and target JSON
        
        Args:
            input_json: Input JSON data
            target_json: Target JSON structure
            
        Returns:
            str: Explanation of differences
        """
        try:
            analysis = await self.analyze_json_structure(input_json, target_json)
            
            # Extract relevant parts from analysis
            summary = analysis.get("summary", "")
            mappings = analysis.get("mappings", [])
            issues = analysis.get("issues", [])
            
            # Format as readable text
            explanation_parts = []
            
            if summary:
                explanation_parts.append(f"Summary: {summary}")
            
            if mappings:
                explanation_parts.append("Key Mappings:")
                for mapping in mappings[:5]:  # Limit to top 5
                    if isinstance(mapping, dict):
                        explanation_parts.append(f"  - {mapping.get('description', str(mapping))}")
                    else:
                        explanation_parts.append(f"  - {mapping}")
            
            if issues:
                explanation_parts.append("Potential Issues:")
                for issue in issues[:3]:  # Limit to top 3
                    if isinstance(issue, dict):
                        explanation_parts.append(f"  - {issue.get('description', str(issue))}")
                    else:
                        explanation_parts.append(f"  - {issue}")
            
            return "\n".join(explanation_parts)
            
        except Exception as e:
            logger.error(f"Error explaining differences: {str(e)}")
            return f"Unable to generate explanation: {str(e)}"
    
    async def explain_transformation(
        self,
        input_json: Dict[str, Any],
        target_json: Dict[str, Any]
    ) -> str:
        """
        Get detailed explanation of transformation process
        
        Args:
            input_json: Input JSON data
            target_json: Target JSON structure
            
        Returns:
            str: Detailed transformation explanation
        """
        try:
            analysis = await self.analyze_json_structure(input_json, target_json)
            
            suggestions = analysis.get("suggestions", [])
            
            explanation_parts = [
                "Transformation Process:",
                ""
            ]
            
            if suggestions:
                explanation_parts.append("Recommended Steps:")
                for i, suggestion in enumerate(suggestions[:5], 1):
                    if isinstance(suggestion, dict):
                        explanation_parts.append(f"{i}. {suggestion.get('description', str(suggestion))}")
                    else:
                        explanation_parts.append(f"{i}. {suggestion}")
            
            return "\n".join(explanation_parts)
            
        except Exception as e:
            logger.error(f"Error explaining transformation: {str(e)}")
            return f"Unable to generate transformation explanation: {str(e)}"


# Global singleton instance
gemini_bridge = GeminiBridge()


# Cleanup function for application shutdown
async def cleanup_gemini_bridge():
    """Close Gemini Bridge client on shutdown"""
    await gemini_bridge.close()
    logger.info("Gemini Bridge client closed")