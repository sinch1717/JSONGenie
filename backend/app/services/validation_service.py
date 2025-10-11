import json
import re
from typing import Dict, Any, List, Optional
from jsonschema import validate, ValidationError, Draft7Validator
from datetime import datetime


class ValidationService:
    """Service for JSON validation and structure comparison"""
    
    def __init__(self):
        self.pan_pattern = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')
        self.aadhaar_pattern = re.compile(r'^\d{12}$')
        self.email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        self.phone_pattern = re.compile(r'^\+?91?[6-9]\d{9}$')
    
    def validate_json(self, json_data: Any) -> bool:
        """
        Basic JSON structure validation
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
    
    def validate_against_schema(
        self,
        json_data: Dict[str, Any],
        schema: Dict[str, Any]
    ) -> bool:
        """
        Validate JSON against JSON Schema
        """
        try:
            validate(instance=json_data, schema=schema)
            return True
        except ValidationError:
            return False
    
    def get_validation_errors(
        self,
        json_data: Dict[str, Any],
        schema: Dict[str, Any]
    ) -> List[str]:
        """
        Get detailed validation errors
        """
        validator = Draft7Validator(schema)
        errors = []
        
        for error in validator.iter_errors(json_data):
            errors.append(f"{'.'.join(str(p) for p in error.path)}: {error.message}")
        
        return errors
    
    def validate_fintech_data(
        self,
        json_data: Dict[str, Any],
        data_type: str
    ) -> Dict[str, Any]:
        """
        Validate fintech-specific data fields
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
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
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
            if value and not self.aadhaar_pattern.match(str(value)):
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
        valid_currencies = ['INR', 'USD', 'EUR', 'GBP', 'AED']
        for field, value in currency_fields.items():
            if value and str(value).upper() not in valid_currencies:
                errors.append(f"Invalid currency code: {field}")
        
        # Check transaction ID exists
        id_fields = self._find_fields(data, ['transactionId', 'txnId', 'id', 'reference'])
        if not any(id_fields.values()):
            errors.append("Transaction ID is required")
        
        return errors
    
    def _validate_payment(self, data: Dict[str, Any]) -> List[str]:
        """Validate payment data"""
        return self._validate_transaction(data)  # Similar validation
    
    def _find_fields(
        self,
        data: Dict[str, Any],
        field_names: List[str],
        prefix: str = ""
    ) -> Dict[str, Any]:
        """
        Recursively find fields by name (case-insensitive)
        """
        found = {}
        
        for key, value in data.items():
            current_path = f"{prefix}.{key}" if prefix else key
            
            # Check if this key matches any field name
            if key.lower() in [f.lower() for f in field_names]:
                found[current_path] = value
            
            # Recurse into nested objects
            if isinstance(value, dict):
                found.update(self._find_fields(value, field_names, current_path))
        
        return found
    
    def compare_structures(
        self,
        json1: Dict[str, Any],
        json2: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compare two JSON structures and identify differences
        """
        differences = []
        
        # Get all paths in both JSONs
        paths1 = self._get_all_paths(json1)
        paths2 = self._get_all_paths(json2)
        
        # Find missing paths
        missing_in_2 = paths1 - paths2
        missing_in_1 = paths2 - paths1
        
        if missing_in_2:
            differences.append(f"Fields in first but not in second: {list(missing_in_2)}")
        if missing_in_1:
            differences.append(f"Fields in second but not in first: {list(missing_in_1)}")
        
        # Compare common paths
        common_paths = paths1 & paths2
        for path in common_paths:
            val1 = self._get_value_by_path(json1, path)
            val2 = self._get_value_by_path(json2, path)
            
            if type(val1) != type(val2):
                differences.append(f"Type mismatch at {path}: {type(val1).__name__} vs {type(val2).__name__}")
        
        return {
            "match": len(differences) == 0,
            "differences": differences,
            "similarity_score": self._calculate_similarity(json1, json2)
        }
    
    def _get_all_paths(
        self,
        data: Any,
        prefix: str = ""
    ) -> set:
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