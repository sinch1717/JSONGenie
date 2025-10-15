"""
Transformation endpoints for JSONGenie API
Handles generate, validate, analyze, and preview operations.
"""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse
import logging
from typing import Dict, Any

from app.models.schemas import (
    GenerateRequest,
    GenerateResponse,
    ValidateRequest,
    ValidateResponse,
    AnalyzeRequest,
    AnalyzeResponse,
    PreviewRequest,
    PreviewResponse,
    ErrorResponse,
)
from app.ai_engine.llm_service import LLMService
from app.ai_engine.jolt_executor import JoltExecutor
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize services
llm_service = LLMService()
jolt_executor = JoltExecutor()


@router.post(
    "/generate",
    response_model=GenerateResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate JOLT specification",
    description="Generate a JOLT transformation spec from natural language instruction",
    responses={
        200: {
            "description": "JOLT spec generated successfully",
            "model": GenerateResponse,
        },
        400: {"description": "Invalid request", "model": ErrorResponse},
        500: {"description": "Server error", "model": ErrorResponse},
    }
)
async def generate_jolt(request: GenerateRequest) -> GenerateResponse:
    """
    Generate a JOLT specification from natural language instruction.
    
    This endpoint uses LLM to convert a natural language transformation
    instruction into a valid JOLT specification. Optionally runs a preview
    of the transformation.
    
    Args:
        request: GenerateRequest with source_json, instruction, and options
        
    Returns:
        GenerateResponse with jolt_spec, optional transformed_output, and explanation
        
    Raises:
        HTTPException: If generation fails or invalid input
    """
    try:
        logger.info(f"Generate request: instruction='{request.instruction[:50]}...'")
        
        # Call LLM service to generate JOLT spec
        result = llm_service.generate_jolt(
            source_json=request.source_json,
            instruction=request.instruction,
            options=request.options
        )
        
        # Check if clarification is needed
        if result.get("needs_clarification", False):
            return GenerateResponse(
                jolt_spec=[],
                explanation="",
                needs_clarification=True,
                clarification_question=result.get("question", "Could you provide more details?")
            )
        
        jolt_spec = result["jolt_spec"]
        explanation = result["explanation"]
        
        # If run_preview option is set, execute the transformation
        transformed_output = None
        if request.options.get("run_preview", False):
            try:
                transformed_output = jolt_executor.transform(
                    source_json=request.source_json,
                    jolt_spec=jolt_spec
                )
                logger.info("Preview transformation successful")
            except Exception as e:
                logger.warning(f"Preview transformation failed: {str(e)}")
                # Don't fail the whole request if preview fails
                explanation += f" (Note: Preview failed - {str(e)})"
        
        return GenerateResponse(
            jolt_spec=jolt_spec,
            transformed_output=transformed_output,
            explanation=explanation,
            needs_clarification=False
        )
        
    except ValueError as e:
        logger.error(f"Validation error in generate: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "Validation Error", "message": str(e)}
        )
    except Exception as e:
        logger.error(f"Error in generate endpoint: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Generation Failed",
                "message": "Failed to generate JOLT specification",
                "detail": str(e) if settings.DEBUG else None
            }
        )


@router.post(
    "/validate",
    response_model=ValidateResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate JOLT specification",
    description="Validate a JOLT spec and test it against sample JSON",
    responses={
        200: {"description": "Validation complete", "model": ValidateResponse},
        400: {"description": "Invalid request", "model": ErrorResponse},
    }
)
async def validate_jolt(request: ValidateRequest) -> ValidateResponse:
    """
    Validate a JOLT specification and test against sample JSON.
    
    Checks if the JOLT spec is syntactically valid and attempts to
    run it against the provided sample JSON.
    
    Args:
        request: ValidateRequest with jolt_spec and sample_json
        
    Returns:
        ValidateResponse with validation results and optional output
    """
    try:
        logger.info(f"Validate request: {len(request.jolt_spec)} operations")
        
        # First, validate the spec structure
        validation_result = jolt_executor.validate_spec(request.jolt_spec)
        
        if not validation_result["valid"]:
            return ValidateResponse(
                valid=False,
                errors=validation_result["errors"],
                warnings=validation_result.get("warnings", [])
            )
        
        # Try to run the transformation
        try:
            output = jolt_executor.transform(
                source_json=request.sample_json,
                jolt_spec=request.jolt_spec
            )
            
            return ValidateResponse(
                valid=True,
                errors=[],
                output=output,
                warnings=validation_result.get("warnings", [])
            )
            
        except Exception as e:
            return ValidateResponse(
                valid=False,
                errors=[f"Transformation failed: {str(e)}"],
                warnings=validation_result.get("warnings", [])
            )
            
    except Exception as e:
        logger.error(f"Error in validate endpoint: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Validation Error",
                "message": str(e)
            }
        )


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze JOLT specification",
    description="Get detailed explanations of each rule in a JOLT spec",
    responses={
        200: {"description": "Analysis complete", "model": AnalyzeResponse},
        500: {"description": "Server error", "model": ErrorResponse},
    }
)
async def analyze_jolt(request: AnalyzeRequest) -> AnalyzeResponse:
    """
    Analyze a JOLT specification and explain each rule in plain English.
    
    Uses LLM to provide detailed explanations of what each rule does
    in the context of the source JSON.
    
    Args:
        request: AnalyzeRequest with jolt_spec and source_json
        
    Returns:
        AnalyzeResponse with per-rule analysis and overall summary
    """
    try:
        logger.info(f"Analyze request: {len(request.jolt_spec)} operations")
        
        result = llm_service.analyze_jolt(
            jolt_spec=request.jolt_spec,
            source_json=request.source_json
        )
        
        return AnalyzeResponse(
            analysis=result["analysis"],
            overall_summary=result["overall_summary"]
        )
        
    except Exception as e:
        logger.error(f"Error in analyze endpoint: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Analysis Failed",
                "message": "Failed to analyze JOLT specification",
                "detail": str(e) if settings.DEBUG else None
            }
        )


@router.post(
    "/preview",
    response_model=PreviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Preview transformation",
    description="Execute a JOLT transformation and return the output",
    responses={
        200: {"description": "Transformation complete", "model": PreviewResponse},
        400: {"description": "Transformation failed", "model": ErrorResponse},
    }
)
async def preview_transformation(request: PreviewRequest) -> PreviewResponse:
    """
    Execute a JOLT transformation and return the output.
    
    Runs the provided JOLT spec against the source JSON and returns
    the transformed result.
    
    Args:
        request: PreviewRequest with source_json and jolt_spec
        
    Returns:
        PreviewResponse with transformed output or errors
    """
    try:
        logger.info(f"Preview request: {len(request.jolt_spec)} operations")
        
        output = jolt_executor.transform(
            source_json=request.source_json,
            jolt_spec=request.jolt_spec
        )
        
        return PreviewResponse(
            output=output,
            success=True,
            errors=[]
        )
        
    except Exception as e:
        logger.error(f"Error in preview endpoint: {str(e)}")
        return PreviewResponse(
            output={},
            success=False,
            errors=[str(e)]
        )