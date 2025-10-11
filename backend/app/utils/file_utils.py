"""
File utility functions for JSON Genie
"""
import json
import logging
import os
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

def ensure_directory(path: Path) -> None:
    """
    Ensure directory exists, create if not
    """
    try:
        path.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.error(f"Failed to create directory {path}: {e}")
        raise

def is_valid_json(file_path: Path) -> bool:
    """
    Check if file contains valid JSON
    """
    try:
        with file_path.open('r', encoding='utf-8') as f:
            json.load(f)
        return True
    except json.JSONDecodeError:
        return False
    except Exception as e:
        logger.error(f"Error checking JSON validity: {e}")
        return False

def load_json_file(file_path: Path) -> Dict[str, Any]:
    """
    Load and parse JSON file
    """
    try:
        with file_path.open('r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {file_path}: {e}")
        raise
    except Exception as e:
        logger.error(f"Error loading JSON file {file_path}: {e}")
        raise

def save_json_file(data: Dict[str, Any], file_path: Path, indent: int = 2) -> None:
    """
    Save data as JSON file
    """
    try:
        # Create directory if needed
        ensure_directory(file_path.parent)
        
        # Write JSON with proper formatting
        with file_path.open('w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error saving JSON file {file_path}: {e}")
        raise

def backup_file(file_path: Path, backup_dir: Optional[Path] = None) -> Path:
    """
    Create backup copy of file
    """
    try:
        if not file_path.exists():
            raise FileNotFoundError(f"Source file {file_path} not found")
            
        # Default backup location
        if backup_dir is None:
            backup_dir = file_path.parent / "backups"
            
        # Create backup dir
        ensure_directory(backup_dir)
        
        # Generate backup filename with timestamp
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = backup_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"
        
        # Copy file
        import shutil
        shutil.copy2(file_path, backup_path)
        
        return backup_path
        
    except Exception as e:
        logger.error(f"Error backing up file {file_path}: {e}")
        raise

def clean_old_backups(backup_dir: Path, keep_days: int = 30) -> None:
    """
    Remove backup files older than specified days
    """
    try:
        if not backup_dir.exists():
            return
            
        from datetime import datetime, timedelta
        cutoff = datetime.now() - timedelta(days=keep_days)
        
        for backup_file in backup_dir.glob("*"):
            if backup_file.stat().st_mtime < cutoff.timestamp():
                backup_file.unlink()
                logger.info(f"Removed old backup: {backup_file}")
                
    except Exception as e:
        logger.error(f"Error cleaning old backups in {backup_dir}: {e}")
        raise
