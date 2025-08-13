"""
Storage management for local files with future S3 integration
"""
import os
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path
import shutil
from datetime import datetime
import json

logger = logging.getLogger(__name__)

class StorageManager:
    """Manages file storage operations (local with future S3 support)"""
    
    def __init__(self, base_path: str = "./data"):
        """
        Initialize storage manager
        
        Args:
            base_path: Base directory for local storage
        """
        self.base_path = Path(base_path)
        self.current_path = self.base_path / "current"
        self.previous_path = self.base_path / "previous"
        self.backup_path = self.base_path / "backups"
        
        # Ensure directories exist
        self._ensure_directories()
        logger.info(f"Storage manager initialized with base path: {self.base_path}")
    
    def _ensure_directories(self):
        """Create necessary directories if they don't exist"""
        for path in [self.current_path, self.previous_path, self.backup_path]:
            path.mkdir(parents=True, exist_ok=True)
    
    def list_current_files(self, extension: str = None) -> List[str]:
        """
        List all files in the current directory
        
        Args:
            extension: File extension to filter by (if None, lists all files)
            
        Returns:
            List of file paths
        """
        try:
            files = []
            if extension:
                for file_path in self.current_path.glob(f"*{extension}"):
                    if file_path.is_file():
                        files.append(str(file_path))
            else:
                # List all files (for Word documents support)
                for file_path in self.current_path.iterdir():
                    if file_path.is_file():
                        files.append(str(file_path))
            
            logger.info(f"Found {len(files)} files in current directory")
            return files
            
        except Exception as e:
            logger.error(f"Error listing current files: {e}")
            return []
    
    def list_previous_files(self, extension: str = None) -> List[str]:
        """
        List all files in the previous directory
        
        Args:
            extension: File extension to filter by (if None, lists all files)
            
        Returns:
            List of file paths
        """
        try:
            files = []
            if extension:
                for file_path in self.previous_path.glob(f"*{extension}"):
                    if file_path.is_file():
                        files.append(str(file_path))
            else:
                # List all files (for Word documents support)
                for file_path in self.previous_path.iterdir():
                    if file_path.is_file():
                        files.append(str(file_path))
            
            logger.info(f"Found {len(files)} files in previous directory")
            return files
            
        except Exception as e:
            logger.error(f"Error listing previous files: {e}")
            return []
    
    def move_current_to_previous(self, filename: str) -> bool:
        """
        Move a file from current to previous directory
        
        Args:
            filename: Name of the file to move
            
        Returns:
            True if successful, False otherwise
        """
        try:
            source_path = self.current_path / filename
            destination_path = self.previous_path / filename
            
            if not source_path.exists():
                logger.warning(f"Source file not found: {source_path}")
                return False
            
            # If destination exists, back it up first
            if destination_path.exists():
                self._backup_file(str(destination_path))
            
            shutil.move(str(source_path), str(destination_path))
            logger.info(f"Successfully moved file: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error moving file {filename}: {e}")
            return False
    
    def copy_current_to_previous(self, filename: str) -> bool:
        """
        Copy a file from current to previous directory
        
        Args:
            filename: Name of the file to copy
            
        Returns:
            True if successful, False otherwise
        """
        try:
            source_path = self.current_path / filename
            destination_path = self.previous_path / filename
            
            if not source_path.exists():
                logger.warning(f"Source file not found: {source_path}")
                return False
            
            # If destination exists, back it up first
            if destination_path.exists():
                self._backup_file(str(destination_path))
            
            shutil.copy2(str(source_path), str(destination_path))
            logger.info(f"Successfully copied file: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error copying file {filename}: {e}")
            return False
    
    def _backup_file(self, file_path: str) -> bool:
        """
        Create a backup of a file with timestamp
        
        Args:
            file_path: Path to the file to backup
            
        Returns:
            True if successful, False otherwise
        """
        try:
            source_path = Path(file_path)
            
            if not source_path.exists():
                logger.warning(f"File not found for backup: {file_path}")
                return False
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"{source_path.stem}_{timestamp}{source_path.suffix}"
            backup_file_path = self.backup_path / backup_filename
            
            shutil.copy2(str(source_path), str(backup_file_path))
            logger.info(f"Created backup: {backup_file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating backup for {file_path}: {e}")
            return False
    
    def get_file_path(self, filename: str, directory: str = "current") -> Optional[str]:
        """
        Get the full path to a file in the specified directory
        
        Args:
            filename: Name of the file
            directory: Directory ("current", "previous", "backup")
            
        Returns:
            Full file path or None if not found
        """
        try:
            if directory == "current":
                file_path = self.current_path / filename
            elif directory == "previous":
                file_path = self.previous_path / filename
            elif directory == "backup":
                file_path = self.backup_path / filename
            else:
                logger.error(f"Invalid directory: {directory}")
                return None
            
            if file_path.exists():
                return str(file_path)
            else:
                logger.warning(f"File not found: {file_path}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting file path for {filename}: {e}")
            return None
    
    def save_change_report(self, changes: Dict[str, Any], filename: str = None) -> bool:
        """
        Save change detection results to a JSON file
        
        Args:
            changes: Change detection results
            filename: Optional filename (defaults to timestamp-based name)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"change_report_{timestamp}.json"
            
            report_path = self.base_path / "reports"
            report_path.mkdir(parents=True, exist_ok=True)
            
            file_path = report_path / filename
            
            # Convert any pandas objects to serializable format
            serializable_changes = self._make_serializable(changes)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(serializable_changes, f, indent=2, default=str)
            
            logger.info(f"Change report saved: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving change report: {e}")
            return False
    
    def _make_serializable(self, obj: Any) -> Any:
        """
        Convert objects to JSON-serializable format
        
        Args:
            obj: Object to convert
            
        Returns:
            Serializable version of the object
        """
        if isinstance(obj, dict):
            return {k: self._make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        elif hasattr(obj, 'isoformat'):  # datetime objects
            return obj.isoformat()
        elif hasattr(obj, 'to_dict'):  # pandas objects
            return obj.to_dict()
        else:
            return obj
    
    def cleanup_old_backups(self, days_to_keep: int = 30) -> int:
        """
        Clean up backup files older than specified days
        
        Args:
            days_to_keep: Number of days to keep backup files
            
        Returns:
            Number of files deleted
        """
        try:
            deleted_count = 0
            cutoff_time = datetime.now().timestamp() - (days_to_keep * 24 * 60 * 60)
            
            for backup_file in self.backup_path.glob("*"):
                if backup_file.is_file() and backup_file.stat().st_mtime < cutoff_time:
                    backup_file.unlink()
                    deleted_count += 1
                    logger.info(f"Deleted old backup: {backup_file}")
            
            logger.info(f"Cleanup completed. Deleted {deleted_count} old backup files")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error during backup cleanup: {e}")
            return 0
    
    # Future S3 integration methods (placeholder for future development)
    def _upload_to_s3(self, file_path: str, s3_key: str) -> bool:
        """
        Upload file to S3 (placeholder for future implementation)
        
        Args:
            file_path: Local file path
            s3_key: S3 object key
            
        Returns:
            True if successful, False otherwise
        """
        # TODO: Implement S3 upload functionality
        logger.info("S3 upload functionality not yet implemented")
        return False
    
    def _download_from_s3(self, s3_key: str, local_path: str) -> bool:
        """
        Download file from S3 (placeholder for future implementation)
        
        Args:
            s3_key: S3 object key
            local_path: Local file path to save to
            
        Returns:
            True if successful, False otherwise
        """
        # TODO: Implement S3 download functionality
        logger.info("S3 download functionality not yet implemented")
        return False
