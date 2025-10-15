"""
LLM Service - LangChain wrapper for provider-agnostic LLM calls
Supports Google Gemini, OpenAI, and Anthropic via LangChain.
"""

import json
import logging
from typing import Dict, Any, Optional
from app.config import settings
from app.ai_engine.prompt_templates import (
    format_generation_prompt,
    format_analysis_prompt,
    format_nl_prompt,
)

logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for LLM-powered JOLT generation and analysis.
    Uses LangChain as abstraction layer for multiple providers.
    """
    
    def __init__(self, provider: Optional[str] = None):
        """
        Initialize LLM service with specified provider.
        
        Args:
            provider: LLM provider name (gemini, openai, anthropic)
                     Defaults to settings.LLM_PROVIDER
        """
        self.provider = provider or settings.LLM_PROVIDER
        self.temperature = settings.LLM_TEMPERATURE
        self.max_retries = settings.LLM_MAX_RETRIES
        self.timeout = settings.LLM_TIMEOUT
        
        # Initialize LangChain LLM based on provider
        self.llm = self._initialize_llm()
        
        logger.info(f"LLMService initialized with provider: {self.provider}")
    
    def _initialize_llm(self):
        """
        Initialize the LangChain LLM instance based on provider.
        
        Returns:
            LangChain LLM instance
        """
        try:
            if self.provider == "gemini":
                return self._initialize_gemini()
            elif self.provider == "openai":
                return self._initialize_openai()
            elif self.provider == "anthropic":
                return self._initialize_anthropic()
            else:
                raise ValueError(f"Unsupported LLM provider: {self.provider}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {str(e)}")
            raise
    
    def _initialize_gemini(self):
        """Initialize Google Gemini via LangChain."""
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            if not settings.GEMINI_API_KEY:
                raise ValueError("GEMINI_API_KEY not set in environment")
            
            return ChatGoogleGenerativeAI(
                model=settings.GEMINI_MODEL,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=self.temperature,
                timeout=self.timeout,
            )
        except ImportError:
            raise ImportError(
                "langchain-google-genai not installed. "
                "Install with: pip install langchain-google-genai"
            )
    
    def _initialize_openai(self):
        """Initialize OpenAI via LangChain."""
        try:
            from langchain_openai import ChatOpenAI
            
            if not settings.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY not set in environment")
            
            return ChatOpenAI(
                model=settings.OPENAI_MODEL,
                api_key=settings.OPENAI_API_KEY,
                temperature=self.temperature,
                timeout=self.timeout,
            )
        except ImportError:
            raise ImportError(
                "langchain-openai not installed. "
                "Install with: pip install langchain-openai"
            )
    
    def _initialize_anthropic(self):
        """Initialize Anthropic Claude via LangChain."""
        try:
            from langchain_anthropic import ChatAnthropic
            
            if not settings.ANTHROPIC_API_KEY:
                raise ValueError("ANTHROPIC_API_KEY not set in environment")
            
            return ChatAnthropic(
                model=settings.ANTHROPIC_MODEL,
                api_key=settings.ANTHROPIC_API_KEY,
                temperature=self.temperature,
                timeout=self.timeout,
            )
        except ImportError:
            raise ImportError(
                "langchain-anthropic not installed. "
                "Install with: pip install langchain-anthropic"
            )
    
    def generate_jolt(
        self,
        source_json: Dict[str, Any],
        instruction: str,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate a JOLT specification from natural language instruction.
        
        Args:
            source_json: Source JSON object
            instruction: Natural language transformation instruction
            options: Optional parameters
            
        Returns:
            Dict with keys: jolt_spec, explanation, and optionally needs_clarification
            
        Raises:
            ValueError: If generation fails after retries
        """
        options = options or {}
        
        # Format the prompt
        prompt = format_generation_prompt(
            source_json=json.dumps(source_json, indent=2),
            instruction=instruction
        )
        
        # Try to get valid response with retries
        for attempt in range(self.max_retries + 1):
            try:
                logger.info(f"LLM generation attempt {attempt + 1}/{self.max_retries + 1}")
                
                # Call LLM
                response = self.llm.invoke(prompt)
                
                # Extract content based on response type
                if hasattr(response, 'content'):
                    content = response.content
                else:
                    content = str(response)
                
                # Parse JSON response
                result = self._parse_json_response(content)
                
                # Validate result structure
                if "needs_clarification" in result and result["needs_clarification"]:
                    return result
                
                if "jolt_spec" not in result or "explanation" not in result:
                    raise ValueError("Response missing required fields")
                
                if not isinstance(result["jolt_spec"], list):
                    raise ValueError("jolt_spec must be a list")
                
                logger.info("JOLT generation successful")
                return result
                
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse JSON response (attempt {attempt + 1}): {str(e)}")
                if attempt < self.max_retries:
                    # Retry with correction prompt
                    prompt = self._create_correction_prompt(content, str(e))
                    continue
                else:
                    raise ValueError(f"Failed to parse LLM response after {self.max_retries + 1} attempts")
            
            except Exception as e:
                logger.error(f"Error in LLM generation (attempt {attempt + 1}): {str(e)}")
                if attempt < self.max_retries:
                    continue
                else:
                    raise ValueError(f"LLM generation failed: {str(e)}")
        
        raise ValueError("Failed to generate valid JOLT spec")
    
    def analyze_jolt(
        self,
        jolt_spec: list,
        source_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze a JOLT specification and explain each rule.
        
        Args:
            jolt_spec: JOLT specification to analyze
            source_json: Source JSON for context
            
        Returns:
            Dict with keys: analysis (list of RuleAnalysis), overall_summary
        """
        # Format the prompt
        prompt = format_analysis_prompt(
            jolt_spec=json.dumps(jolt_spec, indent=2),
            source_json=json.dumps(source_json, indent=2)
        )
        
        try:
            # Call LLM
            response = self.llm.invoke(prompt)
            
            # Extract content
            if hasattr(response, 'content'):
                content = response.content
            else:
                content = str(response)
            
            # Parse JSON response
            result = self._parse_json_response(content)
            
            # Validate structure
            if "analysis" not in result or "overall_summary" not in result:
                raise ValueError("Response missing required fields")
            
            if not isinstance(result["analysis"], list):
                raise ValueError("analysis must be a list")
            
            logger.info("JOLT analysis successful")
            return result
            
        except Exception as e:
            logger.error(f"Error in JOLT analysis: {str(e)}")
            raise ValueError(f"Analysis failed: {str(e)}")
    
    def spec_to_nl(self, jolt_spec: list) -> str:
        """
        Convert JOLT specification to natural language description.
        
        Args:
            jolt_spec: JOLT specification
            
        Returns:
            Human-friendly description string
        """
        # Format the prompt
        prompt = format_nl_prompt(jolt_spec=json.dumps(jolt_spec, indent=2))
        
        try:
            # Call LLM
            response = self.llm.invoke(prompt)
            
            # Extract content
            if hasattr(response, 'content'):
                content = response.content
            else:
                content = str(response)
            
            # Parse JSON response
            result = self._parse_json_response(content)
            
            if "description" not in result:
                raise ValueError("Response missing description field")
            
            return result["description"]
            
        except Exception as e:
            logger.error(f"Error converting spec to NL: {str(e)}")
            return "Unable to generate description"
    
    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """
        Parse JSON from LLM response, handling markdown code blocks.
        
        Args:
            content: Raw LLM response content
            
        Returns:
            Parsed JSON object
            
        Raises:
            json.JSONDecodeError: If parsing fails
        """
        # Remove markdown code blocks if present
        content = content.strip()
        
        # Remove ```json and ``` markers
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        
        if content.endswith("```"):
            content = content[:-3]
        
        content = content.strip()
        
        # Parse JSON
        return json.loads(content)
    
    def _create_correction_prompt(self, previous_response: str, error: str) -> str:
        """
        Create a correction prompt for retry attempts.
        
        Args:
            previous_response: The previous invalid response
            error: The error message
            
        Returns:
            Correction prompt string
        """
        return f"""Your previous response had a JSON parsing error: {error}

Previous response:
{previous_response[:500]}

Please provide a valid JSON response with proper formatting:
- Use double quotes for strings
- No trailing commas
- Ensure all brackets are closed
- Return ONLY the JSON object, no markdown or code blocks

Respond with valid JSON now:"""