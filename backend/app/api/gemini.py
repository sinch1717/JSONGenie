from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from app.services.gemini_bridge import gemini_bridge
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


class AnalysisRequest(BaseModel):
    input_json: Dict[str, Any]
    target_json: Optional[Dict[str, Any]] = None


class ExplanationRequest(BaseModel):
    input_json: Dict[str, Any]
    target_json: Dict[str, Any]
    jolt_spec: Optional[list] = None


class ImprovementRequest(BaseModel):
    jolt_spec: list
    context: Optional[Dict[str, Any]] = None


class ValidationRequest(BaseModel):
    input_json: Dict[str, Any]
    output_json: Dict[str, Any]
    expected_output: Dict[str, Any]


class JOLTDescriptionRequest(BaseModel):
    jolt_spec: list


@router.post("/gemini/analyze")
async def analyze_with_gemini(request: AnalysisRequest):
    """
    Analyze JSON structure using Gemini AI
    """
    try:
        result = await gemini_bridge.analyze_json(
            request.input_json,
            request.target_json
        )
        return result
    except Exception as e:
        logger.error(f"Gemini analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/gemini/explain")
async def explain_with_gemini(request: ExplanationRequest):
    """
    Get natural language explanation of transformation
    """
    try:
        result = await gemini_bridge.explain_mapping(
            request.input_json,
            request.target_json,
            request.jolt_spec
        )
        return result
    except Exception as e:
        logger.error(f"Gemini explanation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/gemini/suggest")
async def suggest_improvements(request: ImprovementRequest):
    """
    Get improvement suggestions for JOLT spec
    """
    try:
        result = await gemini_bridge.suggest_improvements(
            request.jolt_spec,
            request.context
        )
        return result
    except Exception as e:
        logger.error(f"Gemini suggestions failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/gemini/validate")
async def validate_with_gemini(request: ValidationRequest):
    """
    Validate transformation using Gemini
    """
    try:
        result = await gemini_bridge.validate_transformation(
            request.input_json,
            request.output_json,
            request.expected_output
        )
        return result
    except Exception as e:
        logger.error(f"Gemini validation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/gemini/describe")
async def describe_jolt(request: JOLTDescriptionRequest):
    """
    Get natural language description of JOLT spec
    """
    try:
        result = await gemini_bridge.describe_jolt(request.jolt_spec)
        return result
    except Exception as e:
        logger.error(f"Gemini description failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/gemini/health")
async def gemini_health():
    """
    Check Gemini bridge health
    """
    is_healthy = await gemini_bridge.health_check()
    
    if not is_healthy:
        raise HTTPException(
            status_code=503,
            detail="Gemini bridge is not available"
        )
    
    return {
        "status": "healthy",
        "service": "gemini-bridge"
    }