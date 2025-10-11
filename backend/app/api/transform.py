"""
JSON transformation API endpoints
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from datetime import datetime

from app.models.tranformation import (
    TransformRequest,
    TransformResponse,
    GenerateJoltRequest,
    GenerateJoltResponse,
    ValidateJoltRequest,
    ValidateJoltResponse,
    TransformationHistory
)
from app.services.transformation_service import TransformationService
from app.services.validation_service import ValidationService
from app.services.llm_service import LLMService
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()

@router.post("/generate-jolt", response_model=GenerateJoltResponse)
async def generate_jolt_spec(request: GenerateJoltRequest):
    """Generate JOLT specification from input and target JSON"""
    try:
        # Generate JOLT using LLM service
        jolt_spec = await LLMService.generate_jolt_spec(
            input_json=request.input_json,
            target_json=request.target_json,
            use_case=request.use_case
        )
        
        # Validate generated spec
        is_valid, errors = await ValidationService.validate_jolt_spec(jolt_spec)
        
        if not is_valid:
            logger.error(f"Generated JOLT validation failed: {errors}")
            raise HTTPException(
                status_code=400,
                detail={"message": "Generated JOLT validation failed", "errors": errors}
            )
            
        return GenerateJoltResponse(
            jolt_spec=jolt_spec,
            success=True,
            message="JOLT specification generated successfully"
        )
        
    except Exception as e:
        logger.error(f"Error generating JOLT spec: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/apply", response_model=TransformResponse)
async def apply_transformation(request: TransformRequest):
    """Apply JOLT transformation to input JSON"""
    try:
        # Apply transformation
        result = await TransformationService.transform(
            input_json=request.input_json,
            jolt_spec=request.jolt_spec,
            use_case=request.use_case
        )
        
        # Record history
        history = TransformationHistory(
            id=str(datetime.now().timestamp()),
            timestamp=datetime.now(),
            input_json=request.input_json,
            output_json=result["output"],
            use_case=request.use_case,
            success=True,
            processing_time=result["processing_time"],
            user_id=request.user_id
        )
        
        # Save history (async)
        await TransformationService.save_history(history)
        
        return TransformResponse(
            output=result["output"],
            success=True,
            processing_time=result["processing_time"],
            message="Transformation applied successfully"
        )
        
    except Exception as e:
        logger.error(f"Error applying transformation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/validate", response_model=ValidateJoltResponse)
async def validate_jolt(request: ValidateJoltRequest):
    """Validate JOLT specification"""
    try:
        is_valid, errors = await ValidationService.validate_jolt_spec(request.jolt_spec)
        
        return ValidateJoltResponse(
            is_valid=is_valid,
            errors=errors if not is_valid else None,
            message="Validation successful" if is_valid else "Validation failed"
        )
        
    except Exception as e:
        logger.error(f"Error validating JOLT: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history", response_model=List[TransformationHistory])
async def get_history(limit: int = 50, user_id: Optional[str] = None):
    """Get transformation history"""
    try:
        history = await TransformationService.get_history(limit, user_id)
        return history
        
    except Exception as e:
        logger.error(f"Error fetching history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))