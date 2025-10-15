"""
Unit tests for LLM Service
Uses mocking to avoid actual API calls.
"""

import pytest
from unittest.mock import patch, MagicMock
import json

from app.ai_engine.llm_service import LLMService


class TestLLMServiceInitialization:
    """Tests for LLM service initialization"""

    @patch('app.ai_engine.llm_service.settings')
    @patch('app.ai_engine.llm_service.LLMService._initialize_gemini')
    def test_init_gemini(self, mock_init_gemini, mock_settings):
        """Test initialization with Gemini provider"""
        mock_settings.LLM_PROVIDER = "gemini"
        mock_settings.LLM_TEMPERATURE = 0.0
        mock_settings.LLM_MAX_RETRIES = 2
        mock_settings.LLM_TIMEOUT = 30
        mock_init_gemini.return_value = MagicMock()

        service = LLMService()
        assert service.provider == "gemini"
        assert service.temperature == 0.0
        mock_init_gemini.assert_called_once()


class TestGenerateJolt:
    """Tests for generate_jolt method"""

    @patch('app.ai_engine.llm_service.LLMService._initialize_llm')
    def test_generate_jolt_success(self, mock_init_llm):
        """Test successful JOLT generation"""
        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "jolt_spec": [{"operation": "shift", "spec": {"name": "userName"}}],
            "explanation": "Renamed name to userName"
        })
        mock_llm.invoke.return_value = mock_response
        mock_init_llm.return_value = mock_llm

        service = LLMService()
        result = service.generate_jolt(
            source_json={"name": "Alice"},
            instruction="rename name to userName"
        )

        assert "jolt_spec" in result
        assert "explanation" in result
        assert len(result["jolt_spec"]) == 1

    @patch('app.ai_engine.llm_service.LLMService._initialize_llm')
    def test_generate_jolt_needs_clarification(self, mock_init_llm):
        """Test JOLT generation when clarification needed"""
        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "needs_clarification": True,
            "question": "Should I remove null values?"
        })
        mock_llm.invoke.return_value = mock_response
        mock_init_llm.return_value = mock_llm

        service = LLMService()
        result = service.generate_jolt(
            source_json={"name": None},
            instruction="clean up data"
        )

        assert result["needs_clarification"] is True
        assert "question" in result

    @patch('app.ai_engine.llm_service.LLMService._initialize_llm')
    def test_generate_jolt_with_markdown(self, mock_init_llm):
        """Test parsing response with markdown code blocks"""
        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.content = """```json
{
    "jolt_spec": [{"operation": "shift", "spec": {"name": "userName"}}],
    "explanation": "Test"
}
```"""
        mock_llm.invoke.return_value = mock_response
        mock_init_llm.return_value = mock_llm

        service = LLMService()
        result = service.generate_jolt(
            source_json={"name": "Alice"},
            instruction="rename name"
        )

        assert "jolt_spec" in result
        assert "explanation" in result


class TestAnalyzeJolt:
    """Tests for analyze_jolt method"""

    @patch('app.ai_engine.llm_service.LLMService._initialize_llm')
    def test_analyze_jolt_success(self, mock_init_llm):
        """Test successful JOLT analysis"""
        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "analysis": [
                {"rule_index": 0, "operation": "shift", "explanation": "Moves name to userName"}
            ],
            "overall_summary": "Renames the name field"
        })
        mock_llm.invoke.return_value = mock_response
        mock_init_llm.return_value = mock_llm

        service = LLMService()
        result = service.analyze_jolt(
            jolt_spec=[{"operation": "shift", "spec": {"name": "userName"}}],
            source_json={"name": "Alice"}
        )

        assert "analysis" in result
        assert "overall_summary" in result
        assert len(result["analysis"]) == 1


class TestSpecToNL:
    """Tests for spec_to_nl method"""

    @patch('app.ai_engine.llm_service.LLMService._initialize_llm')
    def test_spec_to_nl_success(self, mock_init_llm):
        """Test converting spec to natural language"""
        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "description": "This renames the name field to userName"
        })
        mock_llm.invoke.return_value = mock_response
        mock_init_llm.return_value = mock_llm

        service = LLMService()
        result = service.spec_to_nl(
            jolt_spec=[{"operation": "shift", "spec": {"name": "userName"}}]
        )

        assert isinstance(result, str)
        assert len(result) > 0
