"""
Excel file processing utilities
"""
import pandas as pd
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
import shutil
from datetime import datetime

logger = logging.getLogger(__name__)

class ExcelProcessor:
    """Handles Excel file reading, writing, and processing operations"""
    
    def __init__(self):
        """Initialize the Excel processor"""
        logger.info("Excel processor initialized")
    
    def read_excel_file(self, file_path: str) -> Optional[pd.DataFrame]:
        """
        Read an Excel file and return a DataFrame
        
        Args:
            file_path: Path to the Excel file
            
        Returns:
            DataFrame containing the Excel data, or None if error
        """
        try:
            if not Path(file_path).exists():
                logger.warning(f"Excel file not found: {file_path}")
                return None
            
            df = pd.read_excel(file_path)
            logger.info(f"Successfully read Excel file: {file_path}")
            logger.info(f"Data shape: {df.shape}")
            
            return df
            
        except Exception as e:
            logger.error(f"Error reading Excel file {file_path}: {e}")
            return None
    
    def save_excel_file(self, df: pd.DataFrame, file_path: str) -> bool:
        """
        Save a DataFrame to an Excel file
        
        Args:
            df: DataFrame to save
            file_path: Path where to save the file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Ensure directory exists
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            df.to_excel(file_path, index=False)
            logger.info(f"Successfully saved Excel file: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving Excel file {file_path}: {e}")
            return False
    
    def backup_file(self, source_path: str, backup_dir: str) -> bool:
        """
        Create a backup of an Excel file with timestamp
        
        Args:
            source_path: Path to the source file
            backup_dir: Directory where to store the backup
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not Path(source_path).exists():
                logger.warning(f"Source file not found for backup: {source_path}")
                return False
            
            # Create backup directory if it doesn't exist
            Path(backup_dir).mkdir(parents=True, exist_ok=True)
            
            # Generate backup filename with timestamp
            source_file = Path(source_path)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"{source_file.stem}_{timestamp}{source_file.suffix}"
            backup_path = Path(backup_dir) / backup_filename
            
            # Copy file to backup location
            shutil.copy2(source_path, backup_path)
            logger.info(f"Successfully backed up file: {source_path} -> {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error backing up file {source_path}: {e}")
            return False
    
    def get_file_info(self, file_path: str) -> Dict[str, Any]:
        """
        Get metadata information about an Excel file
        
        Args:
            file_path: Path to the Excel file
            
        Returns:
            Dictionary containing file information
        """
        try:
            file_path_obj = Path(file_path)
            
            if not file_path_obj.exists():
                return {"error": "File not found"}
            
            stat = file_path_obj.stat()
            
            # Try to get Excel-specific info
            df = self.read_excel_file(file_path)
            
            file_info = {
                "file_name": file_path_obj.name,
                "file_path": str(file_path_obj),
                "file_size": stat.st_size,
                "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "created_time": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            }
            
            if df is not None:
                file_info.update({
                    "rows": len(df),
                    "columns": len(df.columns),
                    "column_names": df.columns.tolist(),
                    "has_data": not df.empty
                })
            
            return file_info
            
        except Exception as e:
            logger.error(f"Error getting file info for {file_path}: {e}")
            return {"error": str(e)}
    
    def validate_excel_structure(self, df: pd.DataFrame, expected_columns: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Validate the structure of an Excel DataFrame
        
        Args:
            df: DataFrame to validate
            expected_columns: List of expected column names
            
        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "info": {}
        }
        
        try:
            # Basic checks
            if df.empty:
                validation_result["errors"].append("DataFrame is empty")
                validation_result["is_valid"] = False
            
            # Check for expected columns
            if expected_columns:
                missing_columns = set(expected_columns) - set(df.columns)
                if missing_columns:
                    validation_result["errors"].append(f"Missing columns: {list(missing_columns)}")
                    validation_result["is_valid"] = False
                
                extra_columns = set(df.columns) - set(expected_columns)
                if extra_columns:
                    validation_result["warnings"].append(f"Extra columns found: {list(extra_columns)}")
            
            # Check for duplicate rows
            duplicate_count = df.duplicated().sum()
            if duplicate_count > 0:
                validation_result["warnings"].append(f"Found {duplicate_count} duplicate rows")
            
            # Check for null values
            null_counts = df.isnull().sum()
            null_columns = null_counts[null_counts > 0]
            if not null_columns.empty:
                null_dict = {col: int(count) for col, count in null_columns.to_dict().items()}
                validation_result["warnings"].append(f"Null values found in columns: {null_dict}")
            
            # Add general info
            validation_result["info"] = {
                "total_rows": len(df),
                "total_columns": len(df.columns),
                "column_names": df.columns.tolist(),
                "data_types": {col: str(dtype) for col, dtype in df.dtypes.to_dict().items()}
            }
            
            logger.info(f"Excel validation completed. Valid: {validation_result['is_valid']}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating Excel structure: {e}")
            validation_result["errors"].append(f"Validation error: {str(e)}")
            validation_result["is_valid"] = False
            return validation_result
