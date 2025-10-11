"""
Metadata Manager Service
Manages transformation metadata, history, and tracking using SQLite
"""
import sqlite3
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
import hashlib

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class MetadataManager:
    """
    Manages metadata for transformations, JOLT specs, and file operations
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize metadata manager
        
        Args:
            db_path: Path to SQLite database file
        """
        if db_path is None:
            metadata_dir = Path(settings.WORKSPACE_ROOT) / "metadata"
            metadata_dir.mkdir(parents=True, exist_ok=True)
            db_path = str(metadata_dir / "jsongenie.db")
        
        self.db_path = db_path
        self.conn = None
        self._initialize_database()
        
        logger.info(f"Initialized Metadata Manager: {db_path}")
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get or create database connection"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
        return self.conn
    
    def _initialize_database(self):
        """Create database tables if they don't exist"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Transformations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transformations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transformation_id TEXT UNIQUE NOT NULL,
                input_file TEXT,
                target_file TEXT,
                output_file TEXT,
                jolt_spec_file TEXT,
                status TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                error_message TEXT,
                metadata TEXT
            )
        """)
        
        # JOLT specifications table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jolt_specs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                spec_id TEXT UNIQUE NOT NULL,
                spec_name TEXT,
                spec_content TEXT NOT NULL,
                input_hash TEXT,
                target_hash TEXT,
                version INTEGER DEFAULT 1,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # File changes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS file_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT NOT NULL,
                file_type TEXT,
                change_type TEXT,
                file_hash TEXT,
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed BOOLEAN DEFAULT 0,
                transformation_id TEXT,
                metadata TEXT
            )
        """)
        
        # Validation results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS validations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transformation_id TEXT,
                validation_type TEXT,
                is_valid BOOLEAN,
                errors TEXT,
                warnings TEXT,
                similarity_score REAL,
                validated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        logger.info("Database tables initialized")
    
    async def create_transformation(
        self,
        transformation_id: str,
        input_file: str,
        target_file: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new transformation record
        
        Args:
            transformation_id: Unique transformation ID
            input_file: Path to input file
            target_file: Path to target file
            metadata: Additional metadata
            
        Returns:
            str: Transformation ID
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO transformations 
                (transformation_id, input_file, target_file, status, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (
                transformation_id,
                input_file,
                target_file,
                'pending',
                json.dumps(metadata) if metadata else None
            ))
            
            conn.commit()
            logger.info(f"Created transformation record: {transformation_id}")
            return transformation_id
            
        except sqlite3.IntegrityError:
            logger.warning(f"Transformation already exists: {transformation_id}")
            return transformation_id
        except Exception as e:
            logger.error(f"Error creating transformation: {str(e)}")
            raise
    
    async def update_transformation(
        self,
        transformation_id: str,
        status: Optional[str] = None,
        output_file: Optional[str] = None,
        jolt_spec_file: Optional[str] = None,
        error_message: Optional[str] = None
    ):
        """Update transformation record"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            updates = []
            params = []
            
            if status:
                updates.append("status = ?")
                params.append(status)
            
            if output_file:
                updates.append("output_file = ?")
                params.append(output_file)
            
            if jolt_spec_file:
                updates.append("jolt_spec_file = ?")
                params.append(jolt_spec_file)
            
            if error_message:
                updates.append("error_message = ?")
                params.append(error_message)
            
            if status in ['completed', 'failed']:
                updates.append("completed_at = ?")
                params.append(datetime.now().isoformat())
            
            if updates:
                params.append(transformation_id)
                query = f"UPDATE transformations SET {', '.join(updates)} WHERE transformation_id = ?"
                cursor.execute(query, params)
                conn.commit()
                logger.debug(f"Updated transformation: {transformation_id}")
                
        except Exception as e:
            logger.error(f"Error updating transformation: {str(e)}")
            raise
    
    async def save_jolt_spec(
        self,
        spec_id: str,
        spec_name: str,
        spec_content: List[Dict[str, Any]],
        input_hash: str,
        target_hash: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Save JOLT specification
        
        Args:
            spec_id: Unique spec ID
            spec_name: Human-readable name
            spec_content: JOLT specification content
            input_hash: Hash of input JSON structure
            target_hash: Hash of target JSON structure
            metadata: Additional metadata
            
        Returns:
            str: Spec ID
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Check if spec exists
            cursor.execute(
                "SELECT version FROM jolt_specs WHERE spec_id = ? ORDER BY version DESC LIMIT 1",
                (spec_id,)
            )
            row = cursor.fetchone()
            version = (row[0] + 1) if row else 1
            
            # Deactivate previous versions
            cursor.execute(
                "UPDATE jolt_specs SET is_active = 0 WHERE spec_id = ?",
                (spec_id,)
            )
            
            # Insert new version
            cursor.execute("""
                INSERT INTO jolt_specs 
                (spec_id, spec_name, spec_content, input_hash, target_hash, version, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                spec_id,
                spec_name,
                json.dumps(spec_content),
                input_hash,
                target_hash,
                version,
                json.dumps(metadata) if metadata else None
            ))
            
            conn.commit()
            logger.info(f"Saved JOLT spec: {spec_id} v{version}")
            return spec_id
            
        except Exception as e:
            logger.error(f"Error saving JOLT spec: {str(e)}")
            raise
    
    async def get_jolt_spec(self, spec_id: str, version: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        Retrieve JOLT specification
        
        Args:
            spec_id: Spec ID
            version: Specific version (latest if None)
            
        Returns:
            dict: JOLT spec data or None
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            if version:
                cursor.execute(
                    "SELECT * FROM jolt_specs WHERE spec_id = ? AND version = ?",
                    (spec_id, version)
                )
            else:
                cursor.execute(
                    "SELECT * FROM jolt_specs WHERE spec_id = ? AND is_active = 1 ORDER BY version DESC LIMIT 1",
                    (spec_id,)
                )
            
            row = cursor.fetchone()
            
            if row:
                return {
                    "id": row["id"],
                    "spec_id": row["spec_id"],
                    "spec_name": row["spec_name"],
                    "spec_content": json.loads(row["spec_content"]),
                    "input_hash": row["input_hash"],
                    "target_hash": row["target_hash"],
                    "version": row["version"],
                    "is_active": bool(row["is_active"]),
                    "created_at": row["created_at"],
                    "metadata": json.loads(row["metadata"]) if row["metadata"] else {}
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving JOLT spec: {str(e)}")
            return None
    
    async def log_file_change(
        self,
        file_path: str,
        file_type: str,
        change_type: str,
        file_hash: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Log a file change event
        
        Args:
            file_path: Path to changed file
            file_type: Type of file (input, target, etc.)
            change_type: Type of change (created, modified, deleted)
            file_hash: Hash of file content
            metadata: Additional metadata
            
        Returns:
            int: Change record ID
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO file_changes 
                (file_path, file_type, change_type, file_hash, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (
                file_path,
                file_type,
                change_type,
                file_hash,
                json.dumps(metadata) if metadata else None
            ))
            
            conn.commit()
            change_id = cursor.lastrowid
            logger.debug(f"Logged file change: {file_path} ({change_type})")
            return change_id
            
        except Exception as e:
            logger.error(f"Error logging file change: {str(e)}")
            raise
    
    async def save_validation_result(
        self,
        transformation_id: str,
        validation_type: str,
        is_valid: bool,
        errors: List[str],
        warnings: List[str],
        similarity_score: float
    ):
        """Save validation results"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO validations 
                (transformation_id, validation_type, is_valid, errors, warnings, similarity_score)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                transformation_id,
                validation_type,
                is_valid,
                json.dumps(errors),
                json.dumps(warnings),
                similarity_score
            ))
            
            conn.commit()
            logger.debug(f"Saved validation result for {transformation_id}")
            
        except Exception as e:
            logger.error(f"Error saving validation result: {str(e)}")
            raise
    
    async def get_transformation_history(
        self,
        limit: int = 50,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get transformation history
        
        Args:
            limit: Maximum number of records
            status: Filter by status
            
        Returns:
            list: Transformation records
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            if status:
                cursor.execute(
                    "SELECT * FROM transformations WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status, limit)
                )
            else:
                cursor.execute(
                    "SELECT * FROM transformations ORDER BY created_at DESC LIMIT ?",
                    (limit,)
                )
            
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row["id"],
                    "transformation_id": row["transformation_id"],
                    "input_file": row["input_file"],
                    "target_file": row["target_file"],
                    "output_file": row["output_file"],
                    "jolt_spec_file": row["jolt_spec_file"],
                    "status": row["status"],
                    "created_at": row["created_at"],
                    "completed_at": row["completed_at"],
                    "error_message": row["error_message"],
                    "metadata": json.loads(row["metadata"]) if row["metadata"] else {}
                }
                for row in rows
            ]
            
        except Exception as e:
            logger.error(f"Error getting transformation history: {str(e)}")
            return []
    
    async def get_unprocessed_changes(self) -> List[Dict[str, Any]]:
        """Get unprocessed file changes"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT * FROM file_changes WHERE processed = 0 ORDER BY detected_at ASC"
            )
            
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row["id"],
                    "file_path": row["file_path"],
                    "file_type": row["file_type"],
                    "change_type": row["change_type"],
                    "file_hash": row["file_hash"],
                    "detected_at": row["detected_at"],
                    "metadata": json.loads(row["metadata"]) if row["metadata"] else {}
                }
                for row in rows
            ]
            
        except Exception as e:
            logger.error(f"Error getting unprocessed changes: {str(e)}")
            return []
    
    async def mark_change_processed(self, change_id: int, transformation_id: str):
        """Mark a file change as processed"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute(
                "UPDATE file_changes SET processed = 1, transformation_id = ? WHERE id = ?",
                (transformation_id, change_id)
            )
            
            conn.commit()
            logger.debug(f"Marked change {change_id} as processed")
            
        except Exception as e:
            logger.error(f"Error marking change as processed: {str(e)}")
            raise
    
    def calculate_hash(self, data: Dict[str, Any]) -> str:
        """Calculate hash of JSON data"""
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.md5(json_str.encode()).hexdigest()
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get metadata statistics"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Total transformations
            cursor.execute("SELECT COUNT(*) FROM transformations")
            total_transformations = cursor.fetchone()[0]
            
            # Transformations by status
            cursor.execute("SELECT status, COUNT(*) FROM transformations GROUP BY status")
            status_counts = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Total JOLT specs
            cursor.execute("SELECT COUNT(DISTINCT spec_id) FROM jolt_specs")
            total_specs = cursor.fetchone()[0]
            
            # Active JOLT specs
            cursor.execute("SELECT COUNT(*) FROM jolt_specs WHERE is_active = 1")
            active_specs = cursor.fetchone()[0]
            
            # Unprocessed changes
            cursor.execute("SELECT COUNT(*) FROM file_changes WHERE processed = 0")
            unprocessed_changes = cursor.fetchone()[0]
            
            # Average similarity score
            cursor.execute("SELECT AVG(similarity_score) FROM validations WHERE is_valid = 1")
            avg_similarity = cursor.fetchone()[0] or 0.0
            
            return {
                "total_transformations": total_transformations,
                "status_counts": status_counts,
                "total_jolt_specs": total_specs,
                "active_jolt_specs": active_specs,
                "unprocessed_changes": unprocessed_changes,
                "average_similarity_score": round(avg_similarity, 2)
            }
            
        except Exception as e:
            logger.error(f"Error getting statistics: {str(e)}")
            return {}
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            self.conn = None
            logger.info("Database connection closed")


# Global singleton instance
metadata_manager = MetadataManager()