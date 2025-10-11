"""
JSON Validation Service
Validates JSON structures, transformations, and JOLT specifications
"""
import json
import re
from typing import Dict, Any, List, Optional, Set
from datetime import datetime

from app.utils.logger import get_logger

logger = get_logger(__name__)


class ValidationService:
    """Service for JSON validation and structure comparison"""
    
    def __init__(self):
        # Regex patterns for Indian fintech validations
        self.pan_pattern = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')
        self.aadhaar_pattern = re.compile(r'^\d{12}$')
        self.email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        self.phone_pattern = re.compile(r'^\+?91?[6-9]\d{9}$')
        self.ifsc_pattern = re.compile(r'^[A-Z]{4}0[A-Z0-9]{6}$')
        
        logger.info("Initialized Validation Service")
    
    async def validate_json(self, json_data: Any) -> bool:
        """
        Basic JSON structure validation
        
        Args:
            json_data: Data to validate
            
        Returns:
            bool: True if valid JSON structure
        """
        try:
            if not isinstance(json_data, (dict, list)):
                return False
            
            # Try to serialize and deserialize
            json_str = json.dumps(json_data)
            json.loads(json_str)
            return True
        except (TypeError, ValueError, json.JSONDecodeError):
            return False
    
    async def validate_transformation(
        self,
        input_json: Dict[str, Any],
        transformed_json: Dict[str, Any],
        target_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate a transformation result against target structure
        
        Args:
            input_json: Original input JSON
            transformed_json: Transformed output JSON
            target_json: Expected target structure
            
        Returns:
            dict: Validation results with errors and warnings
        """
        try:
            errors = []
            warnings = []
            
            # Basic validation
            if not await self.validate_json(transformed_json):
                errors.append("Transformed JSON is not valid")
                return {
                    "is_valid": False,
                    "errors": errors,
                    "warnings": warnings,
                    "similarity_score": 0.0
                }
            
            # Compare structures
            comparison = self.compare_structures(transformed_json, target_json)
            
            # Check for missing fields
            if comparison.get("missing_in_transformed"):
                warnings.extend([
                    f"Missing field: {field}" 
                    for field in comparison["missing_in_transformed"]
                ])
            
            # Check for extra fields
            if comparison.get("extra_in_transformed"):
                warnings.extend([
                    f"Extra field: {field}" 
                    for field in comparison["extra_in_transformed"]
                ])
            
            # Check for type mismatches
            if comparison.get("type_mismatches"):
                errors.extend([
                    f"Type mismatch at {field}: expected {expected}, got {actual}"
                    for field, expected, actual in comparison["type_mismatches"]
                ])
            
            is_valid = len(errors) == 0
            similarity = comparison.get("similarity_score", 0.0)
            
            return {
                "is_valid": is_valid,
                "errors": errors,
                "warnings": warnings,
                "similarity_score": similarity,
                "match_percentage": similarity * 100
            }
            
        except Exception as e:
            logger.error(f"Validation error: {str(e)}")
            return {
                "is_valid": False,
                "errors": [str(e)],
                "warnings": [],
                "similarity_score": 0.0
            }
    
    async def validate_jolt_spec(
        self,
        jolt_spec: List[Dict[str, Any]],
        input_json: Dict[str, Any],
        target_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate a JOLT specification
        
        Args:
            jolt_spec: JOLT specification to validate
            input_json: Sample input JSON
            target_json: Expected output structure
            
        Returns:
            dict: Validation results
        """
        try:
            errors = []
            warnings = []
            
            # Check if spec is a list
            if not isinstance(jolt_spec, list):
                errors.append("JOLT spec must be a list of operations")
                return {
                    "is_valid": False,
                    "errors": errors,
                    "warnings": warnings
                }
            
            # Validate each operation
            valid_operations = [
                "shift", "default", "remove", "sort", 
                "cardinality", "modify-overwrite-beta", 
                "modify-default-beta", "modify-define-beta"
            ]
            
            for i, operation in enumerate(jolt_spec):
                if not isinstance(operation, dict):
                    errors.append(f"Operation {i} is not a dictionary")
                    continue
                
                # Check for required 'operation' field
                if "operation" not in operation:
                    errors.append(f"Operation {i} missing 'operation' field")
                    continue
                
                op_type = operation.get("operation", "")
                
                # Validate operation type
                if op_type not in valid_operations:
                    warnings.append(f"Operation {i} has unknown type: {op_type}")
                
                # Check for 'spec' field
                if "spec" not in operation:
                    warnings.append(f"Operation {i} missing 'spec' field")
            
            is_valid = len(errors) == 0
            
            return {
                "is_valid": is_valid,
                "errors": errors,
                "warnings": warnings,
                "operations_count": len(jolt_spec)
            }
            
        except Exception as e:
            logger.error(f"JOLT validation error: {str(e)}")
            return {
                "is_valid": False,
                "errors": [str(e)],
                "warnings": []
            }
    
    def compare_structures(
        self,
        json1: Dict[str, Any],
        json2: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compare two JSON structures and identify differences
        
        Args:
            json1: First JSON structure
            json2: Second JSON structure
            
        Returns:
            dict: Comparison results
        """
        try:
            # Get all paths in both JSONs
            paths1 = self._get_all_paths(json1)
            paths2 = self._get_all_paths(json2)
            
            # Find differences
            missing_in_2 = paths1 - paths2
            missing_in_1 = paths2 - paths1
            common_paths = paths1 & paths2
            
            # Check for type mismatches in common paths
            type_mismatches = []
            for path in common_paths:
                val1 = self._get_value_by_path(json1, path)
                val2 = self._get_value_by_path(json2, path)
                
                if val1 is not None and val2 is not None:
                    if type(val1) != type(val2):
                        type_mismatches.append((
                            path,
                            type(val2).__name__,
                            type(val1).__name__
                        ))
            
            # Calculate similarity
            similarity = self._calculate_similarity(json1, json2)
            
            return {
                "match": len(missing_in_2) == 0 and len(missing_in_1) == 0 and len(type_mismatches) == 0,
                "missing_in_transformed": list(missing_in_2),
                "extra_in_transformed": list(missing_in_1),
                "type_mismatches": type_mismatches,
                "similarity_score": similarity,
                "common_fields": len(common_paths),
                "total_fields_1": len(paths1),
                "total_fields_2": len(paths2)
            }
            
        except Exception as e:
            logger.error(f"Structure comparison error: {str(e)}")
            return {
                "match": False,
                "error": str(e)
            }
    
    async def validate_fintech_data(
        self,
        json_data: Dict[str, Any],
        data_type: str
    ) -> Dict[str, Any]:
        """
        Validate fintech-specific data fields
        
        Args:
            json_data: JSON data to validate
            data_type: Type of fintech data (kyc, loan, transaction, payment)
            
        Returns:
            dict: Validation results
        """
        errors = []
        warnings = []
        
        if data_type == "kyc":
            errors.extend(self._validate_kyc(json_data))
        elif data_type == "loan":
            errors.extend(self._validate_loan(json_data))
        elif data_type == "transaction":
            errors.extend(self._validate_transaction(json_data))
        elif data_type == "payment":
            errors.extend(self._validate_payment(json_data))
        else:
            warnings.append(f"Unknown data type: {data_type}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "data_type": data_type
        }
    
    def _validate_kyc(self, data: Dict[str, Any]) -> List[str]:
        """Validate KYC data"""
        errors = []
        
        # Check PAN format
        pan_fields = self._find_fields(data, ['pan', 'panNumber', 'taxId'])
        for field, value in pan_fields.items():
            if value and not self.pan_pattern.match(str(value)):
                errors.append(f"Invalid PAN format: {field}")
        
        # Check Aadhaar format
        aadhaar_fields = self._find_fields(data, ['aadhaar', 'aadhaarNumber'])
        for field, value in aadhaar_fields.items():
            if value and not self.aadhaar_pattern.match(str(value).replace(' ', '')):
                errors.append(f"Invalid Aadhaar format: {field}")
        
        # Check email
        email_fields = self._find_fields(data, ['email', 'emailAddress'])
        for field, value in email_fields.items():
            if value and not self.email_pattern.match(str(value)):
                errors.append(f"Invalid email format: {field}")
        
        # Check phone
        phone_fields = self._find_fields(data, ['phone', 'mobile', 'phoneNumber'])
        for field, value in phone_fields.items():
            if value and not self.phone_pattern.match(str(value).replace(' ', '').replace('-', '')):
                errors.append(f"Invalid phone format: {field}")
        
        # Check IFSC
        ifsc_fields = self._find_fields(data, ['ifsc', 'ifscCode', 'bankCode'])
        for field, value in ifsc_fields.items():
            if value and not self.ifsc_pattern.match(str(value)):
                errors.append(f"Invalid IFSC code: {field}")
        
        return errors
    
    def _validate_loan(self, data: Dict[str, Any]) -> List[str]:
        """Validate loan application data"""
        errors = []
        
        # Check loan amount is positive
        amount_fields = self._find_fields(data, ['amount', 'loanAmount', 'principal'])
        for field, value in amount_fields.items():
            try:
                if value and float(value) <= 0:
                    errors.append(f"Loan amount must be positive: {field}")
            except (ValueError, TypeError):
                errors.append(f"Invalid amount format: {field}")
        
        # Check interest rate is reasonable (0-30%)
        rate_fields = self._find_fields(data, ['interestRate', 'rate', 'roi'])
        for field, value in rate_fields.items():
            try:
                if value:
                    rate = float(value)
                    if rate < 0 or rate > 30:
                        errors.append(f"Interest rate should be between 0-30%: {field}")
            except (ValueError, TypeError):
                errors.append(f"Invalid interest rate format: {field}")
        
        # Check tenure is positive
        tenure_fields = self._find_fields(data, ['tenure', 'tenureMonths', 'period'])
        for field, value in tenure_fields.items():
            try:
                if value and int(value) <= 0:
                    errors.append(f"Tenure must be positive: {field}")
            except (ValueError, TypeError):
                errors.append(f"Invalid tenure format: {field}")
        
        return errors
    
    def _validate_transaction(self, data: Dict[str, Any]) -> List[str]:
        """Validate transaction data"""
        errors = []
        
        # Check amount is positive
        amount_fields = self._find_fields(data, ['amount', 'value', 'transactionAmount'])
        for field, value in amount_fields.items():
            if isinstance(value, dict):
                amount_value = value.get('value', value.get('amount'))
                if amount_value:
                    try:
                        if float(amount_value) <= 0:
                            errors.append(f"Transaction amount must be positive: {field}")
                    except (ValueError, TypeError):
                        errors.append(f"Invalid amount format: {field}")
            else:
                try:
                    if value and float(value) <= 0:
                        errors.append(f"Transaction amount must be positive: {field}")
                except (ValueError, TypeError):
                    errors.append(f"Invalid amount format: {field}")
        
        # Check currency code
        currency_fields = self._find_fields(data, ['currency', 'currencyCode'])
        valid_currencies = ['INR', 'USD', 'EUR', 'GBP', 'AED', 'SGD', 'AUD']
        for field, value in currency_fields.items():
            if value and str(value).upper() not in valid_currencies:
                errors.append(f"Invalid currency code: {field}")
        
        return errors
    
    def _validate_payment(self, data: Dict[str, Any]) -> List[str]:
        """Validate payment data"""
        return self._validate_transaction(data)
    
    def _find_fields(
        self,
        data: Dict[str, Any],
        field_names: List[str],
        prefix: str = ""
    ) -> Dict[str, Any]:
        """Recursively find fields by name (case-insensitive)"""
        found = {}
        
        if not isinstance(data, dict):
            return found
        
        for key, value in data.items():
            current_path = f"{prefix}.{key}" if prefix else key
            
            # Check if this key matches any field name
            if key.lower() in [f.lower() for f in field_names]:
                found[current_path] = value
            
            # Recurse into nested objects
            if isinstance(value, dict):
                found.update(self._find_fields(value, field_names, current_path))
            elif isinstance(value, list) and value and isinstance(value[0], dict):
                # Handle arrays of objects
                found.update(self._find_fields(value[0], field_names, f"{current_path}[0]"))
        
        return found
    
    def _get_all_paths(self, data: Any, prefix: str = "") -> Set[str]:
        """Get all field paths in JSON"""
        paths = set()
        
        if isinstance(data, dict):
            for key, value in data.items():
                current_path = f"{prefix}.{key}" if prefix else key
                paths.add(current_path)
                paths.update(self._get_all_paths(value, current_path))
        elif isinstance(data, list) and data:
            # For arrays, analyze first element
            paths.update(self._get_all_paths(data[0], f"{prefix}[]"))
        
        return paths
    
    def _get_value_by_path(self, data: Dict[str, Any], path: str) -> Any:
        """Get value from nested dict by dot-notation path"""
        keys = path.replace('[]', '').split('.')
        current = data
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            elif isinstance(current, list) and current:
                current = current[0]
            else:
                return None
        
        return current
    
    def _calculate_similarity(
        self,
        json1: Dict[str, Any],
        json2: Dict[str, Any]
    ) -> float:
        """Calculate structural similarity between two JSONs (0-1)"""
        paths1 = self._get_all_paths(json1)
        paths2 = self._get_all_paths(json2)
        
        if not paths1 and not paths2:
            return 1.0
        
        intersection = len(paths1 & paths2)
        union = len(paths1 | paths2)
        
        return intersection / union if union > 0 else 0.0


# Global singleton instance
validation_service = ValidationService()