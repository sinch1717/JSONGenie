from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime


class TransformRequest(BaseModel):
    """Request model for JSON transformation"""
    input: Dict[str, Any] = Field(..., description="Input JSON data")
    spec: Dict[str, Any] = Field(..., description="JOLT specification")


class TransformResponse(BaseModel):
    """Response model for JSON transformation"""
    output: Dict[str, Any] = Field(..., description="Transformed JSON output")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Transformation metadata")


class GenerateJoltRequest(BaseModel):
    """Request model for JOLT spec generation"""
    input: Dict[str, Any] = Field(..., description="Input JSON structure")
    target: Dict[str, Any] = Field(..., description="Target JSON structure")


class GenerateJoltResponse(BaseModel):
    """Response model for JOLT spec generation"""
    spec: Dict[str, Any] = Field(..., description="Generated JOLT specification")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Generation metadata")


class ValidateJoltRequest(BaseModel):
    """Request model for JOLT validation"""
    spec: Dict[str, Any] = Field(..., description="JOLT specification to validate")
    input: Optional[Dict[str, Any]] = Field(default=None, description="Sample input for testing")


class ValidateJoltResponse(BaseModel):
    """Response model for JOLT validation"""
    valid: bool = Field(..., description="Whether the spec is valid")
    errors: List[str] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")
    suggestions: List[str] = Field(default_factory=list, description="Improvement suggestions")


class TransformationHistory(BaseModel):
    """Model for transformation history record"""
    id: int
    input_file: str
    target_file: Optional[str]
    jolt_spec_file: Optional[str]
    output_file: Optional[str]
    status: str
    error_message: Optional[str]
    created_at: str
    completed_at: Optional[str]
    metadata: Optional[Dict[str, Any]]


class TriggerTransformationRequest(BaseModel):
    """Request model for triggering manual transformation"""
    input_file: str = Field(..., description="Input file name")
    target_file: str = Field(..., description="Target file name")