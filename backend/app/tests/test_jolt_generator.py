"""
Unit tests for JOLT Executor
Tests transformation operations and validation.
"""

import pytest
from app.ai_engine.jolt_executor import JoltExecutor


class TestJoltExecutorValidation:
    """Tests for JOLT spec validation"""

    def setup_method(self):
        self.executor = JoltExecutor()

    def test_validate_valid_spec(self):
        spec = [{"operation": "shift", "spec": {"name": "userName"}}]
        result = self.executor.validate_spec(spec)
        assert result["valid"] is True
        assert len(result["errors"]) == 0

    def test_validate_empty_spec(self):
        spec = []
        result = self.executor.validate_spec(spec)
        assert result["valid"] is False
        assert any("empty" in e.lower() for e in result["errors"])

    def test_validate_invalid_operation(self):
        spec = [{"operation": "unsupported_op", "spec": {}}]
        result = self.executor.validate_spec(spec)
        assert result["valid"] is False
        assert any("not supported" in e.lower() for e in result["errors"])

    def test_validate_missing_spec_key(self):
        spec = [{"operation": "shift"}]
        result = self.executor.validate_spec(spec)
        assert result["valid"] is False
        assert any("missing 'spec'" in e.lower() for e in result["errors"])


class TestShiftOperation:
    """Tests for shift operation"""

    def setup_method(self):
        self.executor = JoltExecutor()

    def test_simple_shift(self):
        source = {"name": "Alice", "age": 30}
        spec = [{"operation": "shift", "spec": {"name": "userName"}}]
        result = self.executor.transform(source, spec)
        assert result["userName"] == "Alice"
        assert "age" not in result

    def test_nested_shift(self):
        source = {"user": {"name": "Alice", "email": "alice@example.com"}}
        spec = [{
            "operation": "shift",
            "spec": {
                "user": {
                    "name": "customer.fullName",
                    "email": "customer.contact.email"
                }
            }
        }]
        result = self.executor.transform(source, spec)
        assert result["customer"]["fullName"] == "Alice"
        assert result["customer"]["contact"]["email"] == "alice@example.com"


class TestRemoveOperation:
    """Tests for remove operation"""

    def setup_method(self):
        self.executor = JoltExecutor()

    def test_simple_remove(self):
        source = {"name": "Alice", "password": "secret", "age": 30}
        spec = [{"operation": "remove", "spec": {"password": ""}}]
        result = self.executor.transform(source, spec)
        assert "password" not in result
        assert "name" in result
        assert "age" in result

    def test_nested_remove(self):
        source = {
            "user": {"name": "Alice", "password": "secret", "email": "alice@example.com"}
        }
        spec = [{"operation": "remove", "spec": {"user": {"password": ""}}}]
        result = self.executor.transform(source, spec)
        assert "password" not in result["user"]
        assert "name" in result["user"]
        assert "email" in result["user"]


class TestDefaultOperation:
    """Tests for default operation"""

    def setup_method(self):
        self.executor = JoltExecutor()

    def test_add_default_fields(self):
        source = {"name": "Alice"}
        spec = [{"operation": "default", "spec": {"status": "active", "version": "1.0"}}]
        result = self.executor.transform(source, spec)
        assert result["status"] == "active"
        assert result["version"] == "1.0"

    def test_default_does_not_overwrite(self):
        source = {"name": "Alice", "status": "inactive"}
        spec = [{"operation": "default", "spec": {"status": "active"}}]
        result = self.executor.transform(source, spec)
        assert result["status"] == "inactive"


class TestModifyOperation:
    """Tests for modify-overwrite-beta operation"""

    def setup_method(self):
        self.executor = JoltExecutor()

    def test_to_upper(self):
        source = {"name": "alice"}
        spec = [{"operation": "modify-overwrite-beta", "spec": {"name": "=toUpper"}}]
        result = self.executor.transform(source, spec)
        assert result["name"] == "ALICE"

    def test_to_lower(self):
        source = {"name": "ALICE"}
        spec = [{"operation": "modify-overwrite-beta", "spec": {"name": "=toLower"}}]
        result = self.executor.transform(source, spec)
        assert result["name"] == "alice"

    def test_to_string(self):
        source = {"age": 30}
        spec = [{"operation": "modify-overwrite-beta", "spec": {"age": "=toString"}}]
        result = self.executor.transform(source, spec)
        assert isinstance(result["age"], str)
        assert result["age"] == "30"


class TestComplexTransformations:
    """Tests for complex multi-operation transformations"""

    def setup_method(self):
        self.executor = JoltExecutor()

    def test_multi_operation_spec(self):
        source = {
            "user": {
                "firstName": "alice",
                "lastName": "smith",
                "password": "secret",
                "age": 30
            }
        }

        spec = [
            {
                "operation": "shift",
                "spec": {
                    "user": {
                        "firstName": "customer.name.first",
                        "lastName": "customer.name.last",
                        "age": "customer.age"
                    }
                }
            },
            {"operation": "default", "spec": {"customer": {"status": "active", "type": "individual"}}},
            {"operation": "modify-overwrite-beta", "spec": {"customer": {"name": {"first": "=toUpper"}}}}
        ]

        result = self.executor.transform(source, spec)
        assert result["customer"]["name"]["first"] == "ALICE"
        assert result["customer"]["name"]["last"] == "smith"
        assert result["customer"]["status"] == "active"
        assert result["customer"]["type"] == "individual"
