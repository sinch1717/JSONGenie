"""
File management API endpoints
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from pathlib import Path
from typing import List, Dict, Any, Optional
import json
import shutil

from app.core.config import settings
from app.utils.logger import get_logger
from app.utils.file_utils import ensure_directory, is_valid_json

logger = get_logger(__name__)
router = APIRouter()

@router.post("/upload")
async def upload_file(file: UploadFile = File(...), directory: str = "inputs"):
    """Upload a JSON file to specified directory"""
    try:
        # Validate directory
        if directory not in ["inputs", "outputs", "jolt_specs", "metadata"]:
            raise HTTPException(status_code=400, detail=f"Invalid directory: {directory}")
        
        target_dir = Path(settings.WORKSPACE_ROOT) / directory
        ensure_directory(target_dir)
        
        # Validate file
        if not file.filename.endswith('.json'):
            raise HTTPException(status_code=400, detail="Only JSON files are supported")
            
        file_path = target_dir / file.filename
        
        # Save file
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Validate JSON content
        if not is_valid_json(file_path):
            file_path.unlink()  # Remove invalid file
            raise HTTPException(status_code=400, detail="Invalid JSON format")
            
        return {"filename": file.filename, "path": str(file_path)}
        
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/list")
async def list_files(directory: str = "inputs") -> List[Dict[str, Any]]:
    """List files in specified directory"""
    try:
        # Validate directory
        if directory not in ["inputs", "outputs", "jolt_specs", "metadata"]:
            raise HTTPException(status_code=400, detail=f"Invalid directory: {directory}")
            
        dir_path = Path(settings.WORKSPACE_ROOT) / directory
        if not dir_path.exists():
            return []
            
        files = []
        for file_path in dir_path.glob("*.json"):
            files.append({
                "name": file_path.name,
                "path": str(file_path),
                "size": file_path.stat().st_size,
                "modified": file_path.stat().st_mtime
            })
            
        return files
        
    except Exception as e:
        logger.error(f"Error listing files: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/content")
async def get_file_content(filename: str, directory: str = "inputs") -> Dict[str, Any]:
    """Get content of a JSON file"""
    try:
        # Validate directory
        if directory not in ["inputs", "outputs", "jolt_specs", "metadata"]:
            raise HTTPException(status_code=400, detail=f"Invalid directory: {directory}")
            
        file_path = Path(settings.WORKSPACE_ROOT) / directory / filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {filename}")
            
        # Read and validate JSON
        try:
            with file_path.open() as f:
                content = json.load(f)
            return content
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON format")
            
    except Exception as e:
        logger.error(f"Error reading file content: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/delete")
async def delete_file(filename: str, directory: str = "inputs"):
    """Delete a file from specified directory"""
    try:
        # Validate directory
        if directory not in ["inputs", "outputs", "jolt_specs", "metadata"]:
            raise HTTPException(status_code=400, detail=f"Invalid directory: {directory}")
            
        file_path = Path(settings.WORKSPACE_ROOT) / directory / filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {filename}")
            
        # Delete file
        file_path.unlink()
        return {"message": f"File {filename} deleted successfully"}
        
    except Exception as e:
        logger.error(f"Error deleting file: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))