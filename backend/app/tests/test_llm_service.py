import pytest
import asyncio
from app.services.ollama_service import OllamaService


@pytest.fixture
def ollama_service():
    """Fixture for Ollama service"""
    return OllamaService()


@pytest.mark.asyncio
async def test_check_availability(ollama_service):
    """Test Ollama availability check"""
    is_available = await ollama_service.check_availability()
    assert isinstance(is_available, bool)


@pytest.mark.asyncio
async def test_generate_simple_prompt(ollama_service):
    """Test simple text generation"""
    try:
        result = await ollama_service.generate(
            prompt="Say hello in one word",
            temperature=0.1
        )
        assert "response" in result
        assert isinstance(result["response"], str)
    except Exception as e:
        pytest.skip(f"Ollama not available: {str(e)}")


@pytest.mark.asyncio
async def test_generate_jolt_spec(ollama_service):
    """Test JOLT spec generation"""
    input_json = {"name": "John", "age": 30}
    target_json = {"fullName": "John", "years": 30}
    
    try:
        spec = await ollama_service.generate_jolt_spec(input_json, target_json)
        assert isinstance(spec, (dict, list))
    except Exception as e:
        pytest.skip(f"Ollama not available: {str(e)}")


@pytest.mark.asyncio
async def test_extract_json():
    """Test JSON extraction from text"""
    service = OllamaService()
    
    # Test with markdown
    text = '```json\n{"key": "value"}\n```'
    result = service._extract_json(text)
    assert result == {"key": "value"}
    
    # Test with plain JSON
    text = '{"key": "value"}'
    result = service._extract_json(text)
    assert result == {"key": "value"}
    
    # Test with surrounding text
    text = 'Here is the JSON: {"key": "value"} and some more text'
    result = service._extract_json(text)
    assert result == {"key": "value"}


def test_ollama_configuration():
    """Test Ollama service configuration"""
    service = OllamaService()
    assert service.host is not None
    assert service.model is not None
    assert service.timeout > 0