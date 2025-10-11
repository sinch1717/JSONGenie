"""
API routes for file upload, management, and browsing
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import json
import shutil
from pathlib import Path
from datetime import datetime

from app.core.config import settings
from app.utils.logger import get_logger
from app.utils.file_utils import (
    save_uploaded_file,
    list_directory_files,
    get_file_info,
    delete_file_safe
)
from app.utils.json_utils import validate_json

logger = get_logger(__name__)
router = APIRouter()


class FileInfo(BaseModel):
    """File information model"""
    name: str
    path: str
    size: int
    type: str
    modified: str
    is_valid_json: bool = False


class DirectoryListing(BaseModel):
    """Directory listing model"""
    directory: str
    files: List[FileInfo]
    total: int


class FileUploadResponse(BaseModel):
    """File upload response"""
    filename: str
    path: str
    size: int
    success: bool
    message: str


class FileMoveRequest(BaseModel):
    """File move/copy request"""
    source_path: str
    destination: str
    operation: str = Field(default="move", description="move or copy")


@router.post("/upload/input", response_model=FileUploadResponse)
async def upload_input_file(file: UploadFile = File(...)):
    """
    Upload input JSON file
    """
    return await _handle_file_upload(file, "inputs")


@router.post("/upload/target", response_model=FileUploadResponse)
async def upload_target_file(file: UploadFile = File(...)):
    """
    Upload target JSON file
    """
    return await _handle_file_upload(file, "targets")


@router.post("/upload/jolt", response_model=FileUploadResponse)
async def upload_jolt_spec(file: UploadFile = File(...)):
    """
    Upload JOLT specification file
    """
    return await _handle_file_upload(file, "jolt_specs")


@router.get("/list/{directory}", response_model=DirectoryListing)
async def list_files(directory: str):
    """
    List files in a workspace directory
    Valid directories: inputs, targets, outputs, jolt_specs, samples
    """
    try:
        # Validate directory name
        valid_dirs = ["inputs", "targets", "outputs", "jolt_specs", "samples", "metadata"]
        if directory not in valid_dirs:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid directory. Must be one of: {', '.join(valid_dirs)}"
            )
        
        dir_path = Path(settings.WORKSPACE_ROOT) / directory
        
        # Create directory if it doesn't exist
        dir_path.mkdir(parents=True, exist_ok=True)
        
        files = await list_directory_files(dir_path)
        
        file_infos = []
        for file_path in files:
            info = await get_file_info(file_path)
            file_infos.append(FileInfo(**info))
        
        return DirectoryListing(
            directory=directory,
            files=file_infos,
            total=len(file_infos)
        )
        
    except Exception as e:
        logger.error(f"Error listing directory {directory}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list directory: {str(e)}")


@router.get("/read/{directory}/{filename}")
async def read_file(directory: str, filename: str):
    """
    Read a file from workspace
    """
    try:
        # Validate directory
        valid_dirs = ["inputs", "targets", "outputs", "jolt_specs", "samples", "metadata"]
        if directory not in valid_dirs:
            raise HTTPException(status_code=400, detail="Invalid directory")
        
        file_path = Path(settings.WORKSPACE_ROOT) / directory / filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        # Read JSON file
        with open(file_path, "r") as f:
            content = json.load(f)
        
        return {
            "filename": filename,
            "directory": directory,
            "content": content,
            "path": str(file_path)
        }
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON file")
    except Exception as e:
        logger.error(f"Error reading file {filename}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to read file: {str(e)}")


@router.get("/download/{directory}/{filename}")
async def download_file(directory: str, filename: str):
    """
    Download a file from workspace
    """
    try:
        valid_dirs = ["inputs", "targets", "outputs", "jolt_specs", "samples"]
        if directory not in valid_dirs:
            raise HTTPException(status_code=400, detail="Invalid directory")
        
        file_path = Path(settings.WORKSPACE_ROOT) / directory / filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        return FileResponse(
            path=str(file_path),
            filename=filename,
            media_type="application/json"
        )
        
    except Exception as e:
        logger.error(f"Error downloading file {filename}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to download file: {str(e)}")


@router.delete("/delete/{directory}/{filename}")
async def delete_file(directory: str, filename: str):
    """
    Delete a file from workspace
    """
    try:
        valid_dirs = ["inputs", "targets", "outputs", "jolt_specs", "samples"]
        if directory not in valid_dirs:
            raise HTTPException(status_code=400, detail="Invalid directory")
        
        file_path = Path(settings.WORKSPACE_ROOT) / directory / filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        success = await delete_file_safe(file_path)
        
        if success:
            return {
                "success": True,
                "message": f"File {filename} deleted successfully"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to delete file")
        
    except Exception as e:
        logger.error(f"Error deleting file {filename}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete file: {str(e)}")


@router.post("/move")
async def move_file(request: FileMoveRequest):
    """
    Move or copy a file within workspace
    """
    try:
        source = Path(request.source_path)
        dest_dir = Path(settings.WORKSPACE_ROOT) / request.destination
        
        if not source.exists():
            raise HTTPException(status_code=404, detail="Source file not found")
        
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / source.name
        
        if request.operation == "move":
            shutil.move(str(source), str(dest_path))
            message = f"Moved {source.name} to {request.destination}"
        elif request.operation == "copy":
            shutil.copy2(str(source), str(dest_path))
            message = f"Copied {source.name} to {request.destination}"
        else:
            raise HTTPException(status_code=400, detail="Invalid operation. Use 'move' or 'copy'")
        
        return {
            "success": True,
            "message": message,
            "new_path": str(dest_path)
        }
        
    except Exception as e:
        logger.error(f"Error moving file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to move file: {str(e)}")


@router.post("/validate")
async def validate_json_file(file: UploadFile = File(...)):
    """
    Validate JSON file without saving
    """
    try:
        content = await file.read()
        data = json.loads(content)
        
        is_valid = validate_json(data)
        
        return {
            "filename": file.filename,
            "is_valid": is_valid,
            "size": len(content),
            "keys": list(data.keys()) if isinstance(data, dict) else None,
            "type": type(data).__name__
        }
        
    except json.JSONDecodeError as e:
        return {
            "filename": file.filename,
            "is_valid": False,
            "error": f"Invalid JSON: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


@router.get("/workspace/status")
async def get_workspace_status():
    """
    Get workspace status and statistics
    """
    try:
        workspace = Path(settings.WORKSPACE_ROOT)
        
        stats = {}
        for dir_name in ["inputs", "targets", "outputs", "jolt_specs", "samples"]:
            dir_path = workspace / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)
            
            files = list(dir_path.glob("*.json"))
            total_size = sum(f.stat().st_size for f in files)
            
            stats[dir_name] = {
                "count": len(files),
                "size": total_size,
                "path": str(dir_path)
            }
        
        return {
            "workspace": str(workspace),
            "directories": stats,
            "total_files": sum(s["count"] for s in stats.values()),
            "total_size": sum(s["size"] for s in stats.values())
        }
        
    except Exception as e:
        logger.error(f"Error getting workspace status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get workspace status: {str(e)}")


# Helper functions
async def _handle_file_upload(file: UploadFile, directory: str) -> FileUploadResponse:
    """Handle file upload to specified directory"""
    try:
        # Validate file type
        if not file.filename.endswith('.json'):
            raise HTTPException(status_code=400, detail="Only JSON files are allowed")
        
        # Read and validate JSON
        content = await file.read()
        try:
            data = json.loads(content)
            if not validate_json(data):
                raise HTTPException(status_code=400, detail="Invalid JSON structure")
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON format")
        
        # Save file
        dest_dir = Path(settings.WORKSPACE_ROOT) / directory
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = await save_uploaded_file(file, dest_dir)
        file_size = Path(file_path).stat().st_size
        
        logger.info(f"File uploaded: {file.filename} to {directory}")
        
        return FileUploadResponse(
            filename=file.filename,
            path=str(file_path),
            size=file_size,
            success=True,
            message=f"File uploaded successfully to {directory}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")