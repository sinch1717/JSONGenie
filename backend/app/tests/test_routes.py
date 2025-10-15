"""
Unit tests for API routes
Tests all endpoints with mocked LLM responses.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import json

from app.main import app

client = TestClient(app)


class TestHealthEndpoint:
    """Tests for /health endpoint"""
    
    def test_health_check(self):
        """Test health check returns OK status"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ok"
        assert "time" in data
        assert "version" in data


class TestRootEndpoint:
    """Tests for / endpoint"""
    
    def test_root(self):
        """Test root endpoint returns welcome message"""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "endpoints" in data


class TestGenerateEndpoint:
    """Tests for /api/generate endpoint"""
    
    @patch('app.routes.transform.llm_service.generate_jolt')
    def test_generate_success(self, mock_generate):
        """Test successful JOLT generation"""
        # Mock LLM response
        mock_generate.return_value = {
            "jolt_spec": [
                {
                    "operation": "shift",
                    "spec": {"name": "userName"}
                }
            ],
            "explanation": "Renamed name to userName"
        }
        
        request_data = {
            "source_json": {"name": "Alice", "age": 30},
            "instruction": "rename name to userName",
            "options": {}
        }
        
        response = client.post("/api/generate", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "jolt_spec" in data
        assert "explanation" in data
        assert len(data["jolt_spec"]) == 1
        assert data["jolt_spec"][0]["operation"] == "shift"
    
    @patch('app.routes.transform.llm_service.generate_jolt')
    @patch('app.routes.transform.jolt_executor.transform')
    def test_generate_with_preview(self, mock_transform, mock_generate):
        """Test JOLT generation with preview"""
        mock_generate.return_value = {
            "jolt_spec": [{"operation": "shift", "spec": {"name": "userName"}}],
            "explanation": "Renamed name to userName"
        }
        mock_transform.return_value = {"userName": "Alice"}
        
        request_data = {
            "source_json": {"name": "Alice"},
            "instruction": "rename name to userName",
            "options": {"run_preview": True}
        }
        
        response = client.post("/api/generate", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "transformed_output" in data
        assert data["transformed_output"]["userName"] == "Alice"
    
    @patch('app.routes.transform.llm_service.generate_jolt')
    def test_generate_needs_clarification(self, mock_generate):
        """Test when LLM needs clarification"""
        mock_generate.return_value = {
            "needs_clarification": True,
            "question": "Should I remove or keep null values?"
        }
        
        request_data = {
            "source_json": {"name": "Alice", "age": None},
            "instruction": "clean up the data",
            "options": {}
        }
        
        response = client.post("/api/generate", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["needs_clarification"] is True
        assert "clarification_question" in data
    
    def test_generate_invalid_request(self):
        """Test generate with invalid request data"""
        request_data = {
            "source_json": {"name": "Alice"},
            "instruction": "",  # Empty instruction
            "options": {}
        }
        
        response = client.post("/api/generate", json=request_data)
        assert response.status_code == 422  # Validation error


class TestValidateEndpoint:
    """Tests for /api/validate endpoint"""
    
    def test_validate_success(self):
        """Test successful validation"""
        request_data = {
            "jolt_spec": [
                {
                    "operation": "shift",
                    "spec": {"name": "userName"}
                }
            ],
            "sample_json": {"name": "Alice", "age": 30}
        }
        
        response = client.post("/api/validate", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "valid" in data
        assert "errors" in data
        assert "output" in data
    
    def test_validate_invalid_spec(self):
        """Test validation with invalid JOLT spec"""
        request_data = {
            "jolt_spec": [
                {
                    "operation": "invalid_operation",
                    "spec": {}
                }
            ],
            "sample_json": {"name": "Alice"}
        }
        
        response = client.post("/api/validate", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["valid"] is False
        assert len(data["errors"]) > 0
    
    def test_validate_empty_spec(self):
        """Test validation with empty spec"""
        request_data = {
            "jolt_spec": [],
            "sample_json": {"name": "Alice"}
        }
        
        response = client.post("/api/validate", json=request_data)
        assert response.status_code == 422  # Validation error


class TestAnalyzeEndpoint:
    """Tests for /api/analyze endpoint"""
    
    @patch('app.routes.transform.llm_service.analyze_jolt')
    def test_analyze_success(self, mock_analyze):
        """Test successful JOLT analysis"""
        mock_analyze.return_value = {
            "analysis": [
                {
                    "rule_index": 0,
                    "operation": "shift",
                    "explanation": "Moves the name field to userName"
                }
            ],
            "overall_summary": "This transformation renames the name field"
        }
        
        request_data = {
            "jolt_spec": [
                {
                    "operation": "shift",
                    "spec": {"name": "userName"}
                }
            ],
            "source_json": {"name": "Alice"}
        }
        
        response = client.post("/api/analyze", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "analysis" in data
        assert "overall_summary" in data
        assert len(data["analysis"]) == 1


class TestPreviewEndpoint:
    """Tests for /api/preview endpoint"""
    
    def test_preview_success(self):
        """Test successful transformation preview"""
        request_data = {
            "source_json": {"name": "Alice", "age": 30},
            "jolt_spec": [
                {
                    "operation": "shift",
                    "spec": {"name": "userName"}
                }
            ]
        }
        
        response = client.post("/api/preview", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "output" in data
        assert "userName" in data["output"]
    
    def test_preview_transformation_error(self):
        """Test preview with transformation error"""
        request_data = {
            "source_json": {"name": "Alice"},
            "jolt_spec": [
                {
                    "operation": "invalid_op",
                    "spec": {}
                }
            ]
        }
        
        response = client.post("/api/preview", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is False
        assert len(data["errors"]) > 0