from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class UseCaseType(str, Enum):
    """Supported fintech use cases"""
    GENERAL = "general"
    KYC = "kyc"
    LOAN = "loan"
    TRANSACTION = "transaction"
    PAYMENT = "payment"
    CUSTOMER = "customer"


class TransformationType(str, Enum):
    """Type of transformation"""
    DIRECT = "direct"  # Direct JSON to JSON
    JOLT = "jolt"  # Using JOLT specification
    AI_ASSISTED = "ai_assisted"  # AI-powered transformation


class TransformationRequest(BaseModel):
    """Request model for JSON transformation"""
    input_json: Dict[str, Any] = Field(..., description="Source JSON to transform")
    target_json: Optional[Dict[str, Any]] = Field(None, description="Target JSON structure")
    prompt: Optional[str] = Field(None, description="Natural language description")
    use_case: UseCaseType = Field(UseCaseType.GENERAL, description="Fintech use case type")
    transformation_type: Optional[TransformationType] = Field(
        TransformationType.AI_ASSISTED,
        description="Type of transformation to apply"
    )
    
    @validator('input_json')
    def validate_input_not_empty(cls, v):
        if not v:
            raise ValueError("input_json cannot be empty")
        return v
    
    @validator('target_json', 'prompt')
    def validate_at_least_one(cls, v, values):
        if 'target_json' in values and not values.get('target_json') and not v:
            raise ValueError("Either target_json or prompt must be provided")
        return v


class JOLTGenerationRequest(BaseModel):
    """Request model for JOLT spec generation"""
    input_json: Dict[str, Any] = Field(..., description="Source JSON structure")
    target_json: Dict[str, Any] = Field(..., description="Target JSON structure")
    description: Optional[str] = Field(None, description="Optional description of transformation")
    use_case: UseCaseType = Field(UseCaseType.GENERAL, description="Fintech use case")


class ValidationRequest(BaseModel):
    """Request model for JSON validation"""
    json_data: Dict[str, Any] = Field(..., description="JSON data to validate")
    schema: Optional[Dict[str, Any]] = Field(None, description="JSON Schema for validation")
    strict: bool = Field(False, description="Enable strict validation")


class TransformationResponse(BaseModel):
    """Response model for transformation"""
    success: bool = Field(..., description="Whether transformation succeeded")
    output_json: Optional[Dict[str, Any]] = Field(None, description="Transformed JSON output")
    jolt_spec: Optional[List[Dict[str, Any]]] = Field(None, description="Generated JOLT specification")
    transformation_steps: Optional[List[str]] = Field(None, description="Step-by-step transformation logic")
    confidence_score: Optional[float] = Field(None, description="AI confidence in transformation (0-1)")
    warnings: Optional[List[str]] = Field(None, description="Any warnings during transformation")
    error: Optional[str] = Field(None, description="Error message if failed")
    processing_time: float = Field(..., description="Processing time in seconds")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class JOLTSpecResponse(BaseModel):
    """Response model for JOLT specification generation"""
    success: bool
    jolt_spec: Optional[List[Dict[str, Any]]] = None
    explanation: Optional[str] = None
    test_result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    processing_time: float


class ValidationResponse(BaseModel):
    """Response model for JSON validation"""
    valid: bool = Field(..., description="Whether JSON is valid")
    structure_valid: bool = Field(..., description="Whether structure is valid")
    schema_valid: Optional[bool] = Field(None, description="Whether schema validation passed")
    errors: Optional[List[str]] = Field(None, description="List of validation errors")
    warnings: Optional[List[str]] = Field(None, description="List of validation warnings")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Service status")
    timestamp: str = Field(..., description="Current timestamp")
    version: str = Field(..., description="API version")
    services: Optional[Dict[str, str]] = Field(None, description="Status of dependent services")


class TemplateInfo(BaseModel):
    """Information about a transformation template"""
    name: str
    description: str
    use_case: UseCaseType
    input_example: Dict[str, Any]
    output_example: Dict[str, Any]
    jolt_spec: Optional[List[Dict[str, Any]]] = None


class TemplatesResponse(BaseModel):
    """Response containing available templates"""
    templates: Dict[str, TemplateInfo]


class FieldMapping(BaseModel):
    """Represents a field mapping between source and target"""
    source_path: str = Field(..., description="JSONPath in source")
    target_path: str = Field(..., description="JSONPath in target")
    transformation: Optional[str] = Field(None, description="Transformation function if any")
    data_type: Optional[str] = Field(None, description="Expected data type")
    required: bool = Field(True, description="Whether field is required")


class MappingAnalysis(BaseModel):
    """Analysis of field mappings between two schemas"""
    direct_mappings: List[FieldMapping] = Field(default_factory=list)
    complex_mappings: List[FieldMapping] = Field(default_factory=list)
    unmapped_source_fields: List[str] = Field(default_factory=list)
    unmapped_target_fields: List[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)


class ErrorDetail(BaseModel):
    """Detailed error information"""
    code: str
    message: str
    field: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class APIError(BaseModel):
    """Standard API error response"""
    error: ErrorDetail
    timestamp: str
    path: str


# Transformation history (optional - for future enhancement)
class TransformationHistory(BaseModel):
    """Record of a transformation operation"""
    id: str
    timestamp: datetime
    input_json: Dict[str, Any]
    output_json: Dict[str, Any]
    use_case: UseCaseType
    success: bool
    processing_time: float
    user_id: Optional[str] = None