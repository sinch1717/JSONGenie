"""
File utility functions for JSONGenie
Handles file I/O operations, JSON reading/writing, and file management
"""
import json
import aiofiles
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from fastapi import UploadFile
import hashlib

from app.utils.logger import get_logger

logger = get_logger(__name__)


async def save_uploaded_file(upload_file: UploadFile, destination: Path) -> str:
    """
    Save an uploaded file to the specified destination directory
    
    Args:
        upload_file: FastAPI UploadFile object
        destination: Destination directory path
        
    Returns:
        str: Full path to saved file
    """
    try:
        # Ensure destination directory exists
        destination.mkdir(parents=True, exist_ok=True)
        
        # Create safe filename
        filename = sanitize_filename(upload_file.filename)
        file_path = destination / filename
        
        # Handle duplicate filenames
        if file_path.exists():
            base_name = file_path.stem
            extension = file_path.suffix
            counter = 1
            while file_path.exists():
                file_path = destination / f"{base_name}_{counter}{extension}"
                counter += 1
        
        # Write file asynchronously
        async with aiofiles.open(file_path, 'wb') as f:
            content = await upload_file.read()
            await f.write(content)
        
        logger.info(f"Saved uploaded file: {file_path}")
        return str(file_path)
        
    except Exception as e:
        logger.error(f"Error saving uploaded file: {str(e)}")
        raise


async def read_json_file(path: Union[str, Path]) -> Dict[str, Any]:
    """
    Read JSON file from disk asynchronously
    
    Args:
        path: Path to JSON file
        
    Returns:
        dict: Parsed JSON data
    """
    try:
        file_path = Path(path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
            content = await f.read()
            data = json.loads(content)
        
        logger.debug(f"Read JSON file: {file_path}")
        return data
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in file {path}: {str(e)}")
        raise ValueError(f"Invalid JSON format: {str(e)}")
    except Exception as e:
        logger.error(f"Error reading JSON file {path}: {str(e)}")
        raise


async def write_json_file(path: Union[str, Path], data: Dict[str, Any], indent: int = 2) -> None:
    """
    Write JSON data to file asynchronously
    
    Args:
        path: Destination file path
        data: JSON data to write
        indent: JSON indentation level
    """
    try:
        file_path = Path(path)
        
        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write JSON with pretty formatting
        json_str = json.dumps(data, indent=indent, ensure_ascii=False)
        
        async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
            await f.write(json_str)
        
        logger.debug(f"Wrote JSON file: {file_path}")
        
    except Exception as e:
        logger.error(f"Error writing JSON file {path}: {str(e)}")
        raise


def read_json_file_sync(path: Union[str, Path]) -> Dict[str, Any]:
    """
    Read JSON file synchronously (for non-async contexts)
    
    Args:
        path: Path to JSON file
        
    Returns:
        dict: Parsed JSON data
    """
    try:
        file_path = Path(path)
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return data
        
    except Exception as e:
        logger.error(f"Error reading JSON file {path}: {str(e)}")
        raise


def write_json_file_sync(path: Union[str, Path], data: Dict[str, Any], indent: int = 2) -> None:
    """
    Write JSON file synchronously (for non-async contexts)
    
    Args:
        path: Destination file path
        data: JSON data to write
        indent: JSON indentation level
    """
    try:
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
        
    except Exception as e:
        logger.error(f"Error writing JSON file {path}: {str(e)}")
        raise


async def list_directory_files(directory: Path, extension: str = ".json") -> List[Path]:
    """
    List all files in a directory with specified extension
    
    Args:
        directory: Directory path to scan
        extension: File extension to filter (default: .json)
        
    Returns:
        List[Path]: List of file paths
    """
    try:
        if not directory.exists():
            logger.warning(f"Directory does not exist: {directory}")
            return []
        
        files = [f for f in directory.iterdir() if f.is_file() and f.suffix == extension]
        files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        return files
        
    except Exception as e:
        logger.error(f"Error listing directory {directory}: {str(e)}")
        raise


async def get_file_info(file_path: Path) -> Dict[str, Any]:
    """
    Get detailed information about a file
    
    Args:
        file_path: Path to file
        
    Returns:
        dict: File information
    """
    try:
        stat = file_path.stat()
        
        # Check if it's a valid JSON file
        is_valid_json = False
        if file_path.suffix == ".json":
            try:
                data = await read_json_file(file_path)
                is_valid_json = True
            except:
                is_valid_json = False
        
        return {
            "name": file_path.name,
            "path": str(file_path),
            "size": stat.st_size,
            "type": file_path.suffix,
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "is_valid_json": is_valid_json
        }
        
    except Exception as e:
        logger.error(f"Error getting file info for {file_path}: {str(e)}")
        raise


async def delete_file_safe(file_path: Path) -> bool:
    """
    Safely delete a file with error handling
    
    Args:
        file_path: Path to file to delete
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        if file_path.exists() and file_path.is_file():
            file_path.unlink()
            logger.info(f"Deleted file: {file_path}")
            return True
        else:
            logger.warning(f"File not found or not a file: {file_path}")
            return False
            
    except Exception as e:
        logger.error(f"Error deleting file {file_path}: {str(e)}")
        return False


async def copy_file(source: Path, destination: Path) -> bool:
    """
    Copy a file from source to destination
    
    Args:
        source: Source file path
        destination: Destination path (can be directory or file)
        
    Returns:
        bool: True if successful
    """
    try:
        if destination.is_dir():
            destination = destination / source.name
        
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(source), str(destination))
        
        logger.info(f"Copied file from {source} to {destination}")
        return True
        
    except Exception as e:
        logger.error(f"Error copying file: {str(e)}")
        raise


async def move_file(source: Path, destination: Path) -> bool:
    """
    Move a file from source to destination
    
    Args:
        source: Source file path
        destination: Destination path (can be directory or file)
        
    Returns:
        bool: True if successful
    """
    try:
        if destination.is_dir():
            destination = destination / source.name
        
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(destination))
        
        logger.info(f"Moved file from {source} to {destination}")
        return True
        
    except Exception as e:
        logger.error(f"Error moving file: {str(e)}")
        raise


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent directory traversal and invalid characters
    
    Args:
        filename: Original filename
        
    Returns:
        str: Sanitized filename
    """
    # Remove path components
    filename = Path(filename).name
    
    # Replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:250] + ('.' + ext if ext else '')
    
    return filename


async def get_file_hash(file_path: Path, algorithm: str = "md5") -> str:
    """
    Calculate hash of a file
    
    Args:
        file_path: Path to file
        algorithm: Hash algorithm (md5, sha1, sha256)
        
    Returns:
        str: Hexadecimal hash string
    """
    try:
        hash_obj = hashlib.new(algorithm)
        
        async with aiofiles.open(file_path, 'rb') as f:
            while chunk := await f.read(8192):
                hash_obj.update(chunk)
        
        return hash_obj.hexdigest()
        
    except Exception as e:
        logger.error(f"Error calculating file hash: {str(e)}")
        raise


async def ensure_directory(directory: Union[str, Path]) -> Path:
    """
    Ensure a directory exists, create if necessary
    
    Args:
        directory: Directory path
        
    Returns:
        Path: Directory path object
    """
    dir_path = Path(directory)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


async def get_directory_size(directory: Path) -> int:
    """
    Calculate total size of all files in a directory
    
    Args:
        directory: Directory path
        
    Returns:
        int: Total size in bytes
    """
    try:
        total_size = 0
        for file_path in directory.rglob('*'):
            if file_path.is_file():
                total_size += file_path.stat().st_size
        return total_size
        
    except Exception as e:
        logger.error(f"Error calculating directory size: {str(e)}")
        return 0


async def backup_file(file_path: Path, backup_dir: Optional[Path] = None) -> Path:
    """
    Create a backup copy of a file with timestamp
    
    Args:
        file_path: File to backup
        backup_dir: Backup directory (defaults to file's directory)
        
    Returns:
        Path: Path to backup file
    """
    try:
        if backup_dir is None:
            backup_dir = file_path.parent
        
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
        backup_path = backup_dir / backup_name
        
        shutil.copy2(str(file_path), str(backup_path))
        logger.info(f"Created backup: {backup_path}")
        
        return backup_path
        
    except Exception as e:
        logger.error(f"Error creating backup: {str(e)}")
        raise


async def clean_old_files(directory: Path, max_age_days: int = 30, extension: str = ".json") -> int:
    """
    Remove files older than specified age
    
    Args:
        directory: Directory to clean
        max_age_days: Maximum file age in days
        extension: File extension to target
        
    Returns:
        int: Number of files deleted
    """
    try:
        deleted_count = 0
        current_time = datetime.now().timestamp()
        max_age_seconds = max_age_days * 24 * 60 * 60
        
        for file_path in directory.glob(f"*{extension}"):
            if file_path.is_file():
                file_age = current_time - file_path.stat().st_mtime
                if file_age > max_age_seconds:
                    file_path.unlink()
                    deleted_count += 1
                    logger.info(f"Deleted old file: {file_path}")
        
        return deleted_count
        
    except Exception as e:
        logger.error(f"Error cleaning old files: {str(e)}")
        return 0


def is_valid_json_file(file_path: Path) -> bool:
    """
    Check if a file is valid JSON (synchronous)
    
    Args:
        file_path: Path to file
        
    Returns:
        bool: True if valid JSON
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            json.load(f)
        return True
    except:
        return False