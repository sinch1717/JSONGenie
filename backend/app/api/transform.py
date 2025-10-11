"""
API routes for JSON transformation and JOLT spec generation
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import json
from pathlib import Path

from app.services.ollama_service import ollama_service
from app.services.gemini_bridge import gemini_bridge
from app.services.jolt_generator import jolt_generator
from app.services.validation_service import validation_service
from app.core.config import settings
from app.utils.logger import get_logger
from app.utils.json_utils import validate_json, deep_diff

logger = get_logger(__name__)
router = APIRouter()


class TransformRequest(BaseModel):
    """Request model for JSON transformation"""
    input_json: Dict[str, Any] = Field(..., description="Input JSON data")
    target_json: Dict[str, Any] = Field(..., description="Target JSON structure")
    use_gemini: bool = Field(default=False, description="Use Gemini for analysis")
    save_output: bool = Field(default=True, description="Save transformation result")


class TransformResponse(BaseModel):
    """Response model for transformation"""
    transformed_json: Dict[str, Any]
    jolt_spec: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any]
    success: bool


class JOLTGenerateRequest(BaseModel):
    """Request model for JOLT spec generation"""
    input_json: Dict[str, Any]
    target_json: Dict[str, Any]
    save_spec: bool = Field(default=True, description="Save JOLT spec to file")


class JOLTGenerateResponse(BaseModel):
    """Response model for JOLT generation"""
    jolt_spec: Dict[str, Any]
    validation_result: Dict[str, Any]
    spec_path: Optional[str] = None


class AnalysisRequest(BaseModel):
    """Request model for JSON analysis"""
    input_json: Dict[str, Any]
    target_json: Dict[str, Any]
    analysis_type: str = Field(default="mapping", description="Type of analysis")


@router.post("/transform", response_model=TransformResponse)
async def transform_json(request: TransformRequest, background_tasks: BackgroundTasks):
    """
    Transform input JSON to match target structure using Ollama LLM
    """
    try:
        logger.info("Starting JSON transformation")
        
        # Validate input JSONs
        if not validate_json(request.input_json):
            raise HTTPException(status_code=400, detail="Invalid input JSON")
        if not validate_json(request.target_json):
            raise HTTPException(status_code=400, detail="Invalid target JSON")
        
        # Use Gemini for initial analysis if requested
        analysis = None
        if request.use_gemini:
            logger.info("Using Gemini for structure analysis")
            analysis = await gemini_bridge.analyze_json_structure(
                request.input_json,
                request.target_json
            )
        
        # Generate transformation using Ollama
        logger.info("Generating transformation with Ollama")
        transformed = await ollama_service.transform_json(
            input_data=request.input_json,
            target_structure=request.target_json,
            context=analysis
        )
        
        # Generate JOLT spec
        logger.info("Generating JOLT specification")
        jolt_spec = await jolt_generator.generate_spec(
            request.input_json,
            transformed
        )
        
        # Validate the transformation
        validation_result = await validation_service.validate_transformation(
            request.input_json,
            transformed,
            request.target_json
        )
        
        # Save output if requested
        output_path = None
        if request.save_output:
            background_tasks.add_task(
                _save_transformation_result,
                transformed,
                jolt_spec,
                "transform_result"
            )
        
        return TransformResponse(
            transformed_json=transformed,
            jolt_spec=jolt_spec,
            metadata={
                "validation": validation_result,
                "used_gemini": request.use_gemini,
                "analysis": analysis,
                "output_path": output_path
            },
            success=True
        )
        
    except Exception as e:
        logger.error(f"Transformation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Transformation failed: {str(e)}")


@router.post("/generate-jolt", response_model=JOLTGenerateResponse)
async def generate_jolt_spec(request: JOLTGenerateRequest, background_tasks: BackgroundTasks):
    """
    Generate JOLT specification for transforming input to target structure
    """
    try:
        logger.info("Generating JOLT specification")
        
        # Validate JSONs
        if not validate_json(request.input_json):
            raise HTTPException(status_code=400, detail="Invalid input JSON")
        if not validate_json(request.target_json):
            raise HTTPException(status_code=400, detail="Invalid target JSON")
        
        # Generate JOLT spec using Ollama
        jolt_spec = await jolt_generator.generate_spec(
            request.input_json,
            request.target_json
        )
        
        # Validate the generated spec
        validation_result = await validation_service.validate_jolt_spec(
            jolt_spec,
            request.input_json,
            request.target_json
        )
        
        # Save spec if requested
        spec_path = None
        if request.save_spec:
            spec_path = await _save_jolt_spec(jolt_spec, "generated_spec")
            logger.info(f"JOLT spec saved to: {spec_path}")
        
        return JOLTGenerateResponse(
            jolt_spec=jolt_spec,
            validation_result=validation_result,
            spec_path=spec_path
        )
        
    except Exception as e:
        logger.error(f"JOLT generation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"JOLT generation failed: {str(e)}")


@router.post("/analyze")
async def analyze_json(request: AnalysisRequest):
    """
    Analyze JSON structures using Gemini (optional advanced analysis)
    """
    try:
        logger.info(f"Analyzing JSON with type: {request.analysis_type}")
        
        # Validate JSONs
        if not validate_json(request.input_json):
            raise HTTPException(status_code=400, detail="Invalid input JSON")
        if not validate_json(request.target_json):
            raise HTTPException(status_code=400, detail="Invalid target JSON")
        
        # Use Gemini bridge for analysis
        if request.analysis_type == "mapping":
            result = await gemini_bridge.analyze_json_structure(
                request.input_json,
                request.target_json
            )
        elif request.analysis_type == "diff":
            result = await gemini_bridge.explain_differences(
                request.input_json,
                request.target_json
            )
        elif request.analysis_type == "explanation":
            result = await gemini_bridge.explain_transformation(
                request.input_json,
                request.target_json
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unknown analysis type: {request.analysis_type}")
        
        return {
            "analysis": result,
            "type": request.analysis_type,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Analysis error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/validate")
async def validate_transformation(
    input_json: Dict[str, Any],
    transformed_json: Dict[str, Any],
    target_json: Dict[str, Any]
):
    """
    Validate a transformation result against target structure
    """
    try:
        result = await validation_service.validate_transformation(
            input_json,
            transformed_json,
            target_json
        )
        
        return {
            "validation": result,
            "is_valid": result.get("is_valid", False),
            "errors": result.get("errors", []),
            "warnings": result.get("warnings", [])
        }
        
    except Exception as e:
        logger.error(f"Validation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


# Helper functions
async def _save_transformation_result(
    transformed: Dict[str, Any],
    jolt_spec: Optional[Dict[str, Any]],
    name: str
):
    """Save transformation result to output directory"""
    try:
        output_dir = Path(settings.WORKSPACE_ROOT) / "outputs"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save transformed JSON
        output_path = output_dir / f"{name}_output.json"
        with open(output_path, "w") as f:
            json.dump(transformed, f, indent=2)
        
        # Save JOLT spec if available
        if jolt_spec:
            spec_path = output_dir / f"{name}_jolt.json"
            with open(spec_path, "w") as f:
                json.dump(jolt_spec, f, indent=2)
        
        logger.info(f"Saved transformation result to {output_path}")
        
    except Exception as e:
        logger.error(f"Error saving transformation: {str(e)}")


async def _save_jolt_spec(jolt_spec: Dict[str, Any], name: str) -> str:
    """Save JOLT spec to jolt_specs directory"""
    try:
        spec_dir = Path(settings.WORKSPACE_ROOT) / "jolt_specs"
        spec_dir.mkdir(parents=True, exist_ok=True)
        
        spec_path = spec_dir / f"{name}.json"
        with open(spec_path, "w") as f:
            json.dump(jolt_spec, f, indent=2)
        
        return str(spec_path)
        
    except Exception as e:
        logger.error(f"Error saving JOLT spec: {str(e)}")
        raise