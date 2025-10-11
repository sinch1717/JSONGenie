from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime
from app.model import UseCaseType


class TransformRequest(BaseModel):
    """Request model for JSON transformation"""
    input_json: Dict[str, Any] = Field(..., description="Input JSON data to transform")
    jolt_spec: List[Dict[str, Any]] = Field(..., description="JOLT specification to apply")
    use_case: Optional[UseCaseType] = Field(default=UseCaseType.GENERAL, description="Use case for the transformation")
    user_id: Optional[str] = Field(default=None, description="Optional user ID for tracking")


class TransformResponse(BaseModel):
    """Response model for JSON transformation"""
    output: Dict[str, Any] = Field(..., description="Transformed JSON output")
    success: bool = Field(..., description="Whether the transformation was successful")
    processing_time: float = Field(..., description="Time taken for transformation in seconds")
    message: str = Field(..., description="Status or error message")


class GenerateJoltRequest(BaseModel):
    """Request model for JOLT spec generation"""
    input_json: Dict[str, Any] = Field(..., description="Input JSON structure")
    target_json: Dict[str, Any] = Field(..., description="Target JSON structure")
    use_case: Optional[UseCaseType] = Field(default=UseCaseType.GENERAL, description="Use case for generation")


class GenerateJoltResponse(BaseModel):
    """Response model for JOLT spec generation"""
    jolt_spec: List[Dict[str, Any]] = Field(..., description="Generated JOLT specification")
    success: bool = Field(..., description="Whether generation was successful")
    message: str = Field(..., description="Status or error message")


class ValidateJoltRequest(BaseModel):
    """Request model for JOLT validation"""
    jolt_spec: List[Dict[str, Any]] = Field(..., description="JOLT specification to validate")
    test_input: Optional[Dict[str, Any]] = Field(default=None, description="Optional test input for validation")


class ValidateJoltResponse(BaseModel):
    """Response model for JOLT validation"""
    is_valid: bool = Field(..., description="Whether the spec is valid")
    errors: Optional[List[str]] = Field(default=None, description="Validation errors if any")
    message: str = Field(..., description="Validation status message")


class TransformationHistory(BaseModel):
    """Model for transformation history record"""
    id: str = Field(..., description="Unique ID for the transformation")
    timestamp: datetime = Field(..., description="When the transformation occurred")
    input_json: Dict[str, Any] = Field(..., description="Original input JSON")
    output_json: Dict[str, Any] = Field(..., description="Transformed output JSON")
    use_case: UseCaseType = Field(..., description="Use case of the transformation")
    success: bool = Field(..., description="Whether transformation succeeded")
    processing_time: float = Field(..., description="Time taken in seconds")
    user_id: Optional[str] = Field(default=None, description="Optional user ID")