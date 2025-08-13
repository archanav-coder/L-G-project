"""
Configuration settings for the Excel Change Detection Agent
"""
import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class Settings:
    """Application settings loaded from environment variables"""
    
    # Google LLM API
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    
    # File paths
    excel_file_path: str = os.getenv("EXCEL_FILE_PATH", "./data/current/")
    previous_file_path: str = os.getenv("PREVIOUS_FILE_PATH", "./data/previous/")
    log_file_path: str = os.getenv("LOG_FILE_PATH", "./logs/")
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Change detection
    change_threshold: float = float(os.getenv("CHANGE_THRESHOLD", "0.1"))
    enable_auto_backup: bool = os.getenv("ENABLE_AUTO_BACKUP", "true").lower() == "true"
    
    # Future S3 settings
    aws_access_key_id: Optional[str] = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret_access_key: Optional[str] = os.getenv("AWS_SECRET_ACCESS_KEY")
    s3_bucket_name: Optional[str] = os.getenv("S3_BUCKET_NAME")
    s3_region: str = os.getenv("S3_REGION", "us-east-1")
    
    def validate(self) -> bool:
        """Validate required settings"""
        if not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY is required")
        return True

# Global settings instance
settings = Settings()
