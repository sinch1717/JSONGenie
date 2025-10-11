from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import json
from datetime import datetime

# Import services (we'll create these next)
from app.services.llm_service import LLMService
from app.services.transformation_service import TransformationService
from app.services.validation_service import ValidationService

# Initialize FastAPI app
app = FastAPI(
    title="JSONGenie API",
    description="AI-powered JSON transformation and JOLT generation",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
llm_service = LLMService()
transformation_service = TransformationService()
validation_service = ValidationService()


# Pydantic models for request/response
class TransformationRequest(BaseModel):
    input_json: Dict[str, Any]
    target_json: Optional[Dict[str, Any]] = None
    prompt: Optional[str] = None
    use_case: Optional[str] = "general"  # kyc, loan, transaction, general


class JOLTGenerationRequest(BaseModel):
    input_json: Dict[str, Any]
    target_json: Dict[str, Any]
    description: Optional[str] = None


class ValidationRequest(BaseModel):
    json_data: Dict[str, Any]
    schema: Optional[Dict[str, Any]] = None


class TransformationResponse(BaseModel):
    success: bool
    output_json: Optional[Dict[str, Any]] = None
    jolt_spec: Optional[List[Dict[str, Any]]] = None
    transformation_steps: Optional[List[str]] = None
    error: Optional[str] = None
    processing_time: float


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str

# -------------------------
#       End Points
# -------------------------

# Health check endpoint
@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Check if the API is running"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0"
    )


# Main transformation endpoint
@app.post("/api/transform", response_model=TransformationResponse)
async def transform_json(request: TransformationRequest):
    """
    Transform JSON using AI-powered analysis
    Can work with:
    1. Input + Target JSON (generates transformation)
    2. Input + Natural language prompt (generates target and transformation)
    """
    start_time = datetime.now()
    
    try:
        # Validate input JSON
        if not validation_service.validate_json(request.input_json):
            raise HTTPException(status_code=400, detail="Invalid input JSON format")
        
        # Case 1: Both input and target provided
        if request.target_json:
            # Validate target JSON
            if not validation_service.validate_json(request.target_json):
                raise HTTPException(status_code=400, detail="Invalid target JSON format")
            
            # Generate transformation using AI
            result = transformation_service.generate_transformation(
                input_json=request.input_json,
                target_json=request.target_json,
                use_case=request.use_case
            )
        
        # Case 2: Only input + prompt provided
        elif request.prompt:
            # Use LLM to understand prompt and generate transformation
            result = llm_service.prompt_to_transformation(
                input_json=request.input_json,
                prompt=request.prompt,
                use_case=request.use_case
            )
        
        else:
            raise HTTPException(
                status_code=400,
                detail="Either target_json or prompt must be provided"
            )
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return TransformationResponse(
            success=True,
            output_json=result.get("output_json"),
            jolt_spec=result.get("jolt_spec"),
            transformation_steps=result.get("steps"),
            processing_time=processing_time
        )
    
    except Exception as e:
        processing_time = (datetime.now() - start_time).total_seconds()
        return TransformationResponse(
            success=False,
            error=str(e),
            processing_time=processing_time
        )


# Generate JOLT specification
@app.post("/api/generate-jolt")
async def generate_jolt(request: JOLTGenerationRequest):
    """Generate JOLT transformation specification from input/output pair"""
    start_time = datetime.now()
    
    try:
        # Validate JSONs
        if not validation_service.validate_json(request.input_json):
            raise HTTPException(status_code=400, detail="Invalid input JSON")
        if not validation_service.validate_json(request.target_json):
            raise HTTPException(status_code=400, detail="Invalid target JSON")
        
        # Generate JOLT spec using AI
        jolt_spec = llm_service.generate_jolt_spec(
            input_json=request.input_json,
            target_json=request.target_json,
            description=request.description
        )
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "success": True,
            "jolt_spec": jolt_spec,
            "processing_time": processing_time
        }
    
    except Exception as e:
        processing_time = (datetime.now() - start_time).total_seconds()
        return {
            "success": False,
            "error": str(e),
            "processing_time": processing_time
        }


# Validate JSON endpoint
@app.post("/api/validate-json")
async def validate_json(request: ValidationRequest):
    """Validate JSON structure and optionally against a schema"""
    try:
        is_valid = validation_service.validate_json(request.json_data)
        
        if request.schema:
            schema_valid = validation_service.validate_against_schema(
                request.json_data,
                request.schema
            )
            return {
                "valid": is_valid and schema_valid,
                "structure_valid": is_valid,
                "schema_valid": schema_valid
            }
        
        return {
            "valid": is_valid,
            "structure_valid": is_valid
        }
    
    except Exception as e:
        return {
            "valid": False,
            "error": str(e)
        }


# Get example templates
@app.get("/api/templates")
async def get_templates():
    """Get pre-built fintech transformation templates"""
    templates = {
        "kyc": {
            "name": "KYC Data Transformation",
            "description": "Transform customer verification data between systems",
            "input_example": {
                "customer_id": "CUST001",
                "first_name": "John",
                "last_name": "Doe",
                "dob": "1990-01-15",
                "address": {
                    "street": "123 Main St",
                    "city": "Mumbai",
                    "state": "Maharashtra",
                    "zip": "400001"
                },
                "documents": [
                    {"type": "PAN", "number": "ABCDE1234F"},
                    {"type": "AADHAAR", "number": "123456789012"}
                ]
            },
            "output_example": {
                "clientId": "CUST001",
                "fullName": "John Doe",
                "dateOfBirth": "1990-01-15",
                "location": {
                    "addressLine": "123 Main St",
                    "cityName": "Mumbai",
                    "stateName": "Maharashtra",
                    "postalCode": "400001"
                },
                "identityDocs": {
                    "pan": "ABCDE1234F",
                    "aadhaar": "123456789012"
                }
            }
        },
        "loan": {
            "name": "Loan Application Mapping",
            "description": "Convert loan application between bank systems",
            "input_example": {
                "application_id": "LOAN2024001",
                "applicant": {
                    "name": "Priya Sharma",
                    "email": "priya@email.com",
                    "phone": "+919876543210"
                },
                "loan_details": {
                    "amount": 500000,
                    "tenure_months": 60,
                    "purpose": "Home Purchase",
                    "interest_rate": 8.5
                }
            },
            "output_example": {
                "loanApplicationNumber": "LOAN2024001",
                "borrower": {
                    "fullName": "Priya Sharma",
                    "emailAddress": "priya@email.com",
                    "mobileNumber": "+919876543210"
                },
                "loanInformation": {
                    "principalAmount": 500000,
                    "tenureInMonths": 60,
                    "loanPurpose": "Home Purchase",
                    "rateOfInterest": 8.5
                }
            }
        },
        "transaction": {
            "name": "Transaction Record Conversion",
            "description": "Transform payment transaction data",
            "input_example": {
                "txn_id": "TXN123456",
                "timestamp": "2025-01-15T10:30:00Z",
                "from_account": "ACC001",
                "to_account": "ACC002",
                "amount": 1500.00,
                "currency": "INR",
                "status": "completed"
            },
            "output_example": {
                "transactionReference": "TXN123456",
                "transactionDate": "2025-01-15T10:30:00Z",
                "debitAccount": "ACC001",
                "creditAccount": "ACC002",
                "transactionAmount": {
                    "value": 1500.00,
                    "currencyCode": "INR"
                },
                "transactionStatus": "COMPLETED"
            }
        }
    }
    
    return {"templates": templates}


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Welcome to JSONGenie API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/api/health",
            "transform": "/api/transform",
            "generate_jolt": "/api/generate-jolt",
            "validate": "/api/validate-json",
            "templates": "/api/templates"
        },
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)