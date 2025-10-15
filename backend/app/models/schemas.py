"""
Pydantic schemas for request/response validation
"""

from pydantic import BaseModel, Field, field_validator
from typing import Any, Dict, List, Optional, Union
import json


class GenerateRequest(BaseModel):
    """Request schema for /generate endpoint"""
    
    source_json: Dict[str, Any] = Field(
        ...,
        description="Source JSON object to transform",
        examples=[{"user": {"name": "Alice", "age": 30}}]
    )
    instruction: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Natural language transformation instruction",
        examples=["Map user.name to customer.fullName and remove age"]
    )
    options: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Optional configuration (e.g., run_preview: true)"
    )
    
    @field_validator('source_json')
    @classmethod
    def validate_json_size(cls, v):
        """Validate JSON size is reasonable"""
        json_str = json.dumps(v)
        if len(json_str) > 1048576:  # 1MB
            raise ValueError("Source JSON exceeds maximum size of 1MB")
        return v
    
    @field_validator('instruction')
    @classmethod
    def validate_instruction(cls, v):
        """Ensure instruction is not empty after stripping"""
        if not v.strip():
            raise ValueError("Instruction cannot be empty")
        return v.strip()


class GenerateResponse(BaseModel):
    """Response schema for /generate endpoint"""
    
    jolt_spec: List[Dict[str, Any]] = Field(
        ...,
        description="Generated JOLT specification as array of operations"
    )
    transformed_output: Optional[Dict[str, Any]] = Field(
        None,
        description="Preview of transformed JSON (if run_preview was true)"
    )
    explanation: str = Field(
        ...,
        description="Human-readable explanation of the transformation"
    )
    needs_clarification: bool = Field(
        default=False,
        description="Whether the instruction needs clarification"
    )
    clarification_question: Optional[str] = Field(
        None,
        description="Clarifying question if needs_clarification is true"
    )


class ValidateRequest(BaseModel):
    """Request schema for /validate endpoint"""
    
    jolt_spec: List[Dict[str, Any]] = Field(
        ...,
        description="JOLT specification to validate",
        examples=[[{"operation": "shift", "spec": {"name": "userName"}}]]
    )
    sample_json: Dict[str, Any] = Field(
        ...,
        description="Sample JSON to test the specification against",
        examples=[{"name": "Alice", "age": 30}]
    )
    
    @field_validator('jolt_spec')
    @classmethod
    def validate_spec_format(cls, v):
        """Validate JOLT spec is a non-empty list"""
        if not isinstance(v, list):
            raise ValueError("jolt_spec must be a list")
        if len(v) == 0:
            raise ValueError("jolt_spec cannot be empty")
        if len(v) > 100:
            raise ValueError("jolt_spec exceeds maximum of 100 operations")
        return v


class ValidateResponse(BaseModel):
    """Response schema for /validate endpoint"""
    
    valid: bool = Field(
        ...,
        description="Whether the JOLT spec is valid"
    )
    errors: List[str] = Field(
        default_factory=list,
        description="List of validation errors (empty if valid)"
    )
    output: Optional[Dict[str, Any]] = Field(
        None,
        description="Transformed output (if valid)"
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Non-critical warnings about the specification"
    )


class RuleAnalysis(BaseModel):
    """Analysis of a single JOLT rule"""
    
    rule_index: int = Field(
        ...,
        ge=0,
        description="Index of the rule in the JOLT spec"
    )
    operation: str = Field(
        ...,
        description="JOLT operation type (shift, remove, default, etc.)"
    )
    explanation: str = Field(
        ...,
        description="Plain English explanation of what this rule does"
    )


class AnalyzeRequest(BaseModel):
    """Request schema for /analyze endpoint"""
    
    jolt_spec: List[Dict[str, Any]] = Field(
        ...,
        description="JOLT specification to analyze"
    )
    source_json: Dict[str, Any] = Field(
        ...,
        description="Source JSON for context"
    )


class AnalyzeResponse(BaseModel):
    """Response schema for /analyze endpoint"""
    
    analysis: List[RuleAnalysis] = Field(
        ...,
        description="Detailed analysis of each rule in the JOLT spec"
    )
    overall_summary: str = Field(
        ...,
        description="High-level summary of the entire transformation"
    )


class PreviewRequest(BaseModel):
    """Request schema for /preview endpoint"""
    
    source_json: Dict[str, Any] = Field(
        ...,
        description="Source JSON to transform"
    )
    jolt_spec: List[Dict[str, Any]] = Field(
        ...,
        description="JOLT specification to apply"
    )


class PreviewResponse(BaseModel):
    """Response schema for /preview endpoint"""
    
    output: Dict[str, Any] = Field(
        ...,
        description="Transformed JSON output"
    )
    success: bool = Field(
        ...,
        description="Whether the transformation succeeded"
    )
    errors: List[str] = Field(
        default_factory=list,
        description="Any errors encountered during transformation"
    )


class ErrorResponse(BaseModel):
    """Standard error response schema"""
    
    error: str = Field(
        ...,
        description="Error type or category"
    )
    message: str = Field(
        ...,
        description="Human-readable error message"
    )
    detail: Optional[str] = Field(
        None,
        description="Additional error details (only in debug mode)"
    )