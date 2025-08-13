"""
Excel Monitor Agent - Monitors Excel files for changes
"""
import asyncio
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path
import time

from .base_agent import BaseAgent
from src.core import ExcelProcessor, ChangeDetector, StorageManager
from src.config import settings

logger = logging.getLogger(__name__)

class ExcelMonitorAgent(BaseAgent):
    """Agent responsible for monitoring Excel files and detecting changes"""
    
    def __init__(self):
        """Initialize the Excel Monitor Agent"""
        super().__init__(
            agent_id="excel_monitor_001",
            name="Excel Monitor Agent"
        )
        
        # Initialize core components
        self.excel_processor = ExcelProcessor()
        self.change_detector = ChangeDetector()
        self.storage_manager = StorageManager()
        
        # Configuration
        self.monitoring_interval = 60  # seconds
        self.is_monitoring = False
        
        # Callback for when changes are detected
        self.on_changes_detected = None
        
        logger.info("Excel Monitor Agent initialized")
    
    def set_change_callback(self, callback):
        """Set a callback function to be called when changes are detected"""
        self.on_changes_detected = callback
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a monitoring task
        
        Args:
            task: Task dictionary with operation details
            
        Returns:
            Execution results
        """
        try:
            self.update_status("executing")
            operation = task.get("operation", "monitor_once")
            
            if operation == "monitor_once":
                return await self._monitor_once(task)
            elif operation == "start_monitoring":
                return await self._start_continuous_monitoring(task)
            elif operation == "stop_monitoring":
                return await self._stop_monitoring()
            elif operation == "compare_files":
                return await self._compare_specific_files(task)
            else:
                raise ValueError(f"Unknown operation: {operation}")
                
        except Exception as e:
            logger.error(f"Error executing task: {e}")
            self.update_status("error")
            return {
                "success": False,
                "error": str(e),
                "agent_id": self.agent_id
            }
    
    async def _monitor_once(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform a single monitoring check
        
        Args:
            task: Task details
            
        Returns:
            Monitoring results
        """
        try:
            self.log_activity("Starting single monitoring check")
            
            # Get current files
            current_files = self.storage_manager.list_current_files()
            
            if not current_files:
                return {
                    "success": True,
                    "message": "No files found in current directory",
                    "changes_detected": False,
                    "agent_id": self.agent_id
                }
            
            all_changes = []
            
            for current_file_path in current_files:
                file_name = Path(current_file_path).name
                previous_file_path = self.storage_manager.get_file_path(file_name, "previous")
                
                if previous_file_path:
                    # Compare with previous version
                    changes = await self._compare_files(current_file_path, previous_file_path)
                    if changes and changes.get("summary", {}).get("total_added", 0) + \
                       changes.get("summary", {}).get("total_modified", 0) + \
                       changes.get("summary", {}).get("total_deleted", 0) > 0:
                        
                        changes["file_name"] = file_name
                        all_changes.append(changes)
                        
                        # Save change report
                        self.storage_manager.save_change_report(
                            changes, 
                            f"changes_{file_name}_{int(time.time())}.json"
                        )
                else:
                    # New file (no previous version)
                    self.log_activity(f"New file detected: {file_name}")
                    all_changes.append({
                        "file_name": file_name,
                        "type": "new_file",
                        "message": "No previous version found"
                    })
            
            # Update status
            changes_detected = len(all_changes) > 0
            self.update_status("completed")
            
            return {
                "success": True,
                "changes_detected": changes_detected,
                "total_files_checked": len(current_files),
                "files_with_changes": len(all_changes),
                "changes": all_changes,
                "agent_id": self.agent_id
            }
            
        except Exception as e:
            logger.error(f"Error in single monitoring check: {e}")
            raise
    
    async def _compare_files(self, current_file: str, previous_file: str) -> Optional[Dict[str, Any]]:
        """
        Compare two Excel files and detect changes
        
        Args:
            current_file: Path to current file
            previous_file: Path to previous file
            
        Returns:
            Change detection results
        """
        try:
            self.log_activity(f"Comparing files: {Path(current_file).name}")
            
            # Read both files
            current_df = self.excel_processor.read_excel_file(current_file)
            previous_df = self.excel_processor.read_excel_file(previous_file)
            
            if current_df is None or previous_df is None:
                logger.error("Failed to read one or both Excel files")
                return None
            
            # Quick check first
            if not self.change_detector.quick_change_check(current_df, previous_df):
                self.log_activity("No changes detected (quick check)")
                return {
                    "summary": {
                        "total_added": 0,
                        "total_modified": 0,
                        "total_deleted": 0,
                        "change_percentage": 0.0
                    }
                }
            
            # Detailed change detection
            task_config = self.get_state_value("comparison_config", {})
            key_column = task_config.get("key_column")
            
            changes = self.change_detector.detect_changes(
                current_df, 
                previous_df, 
                key_column
            )
            
            self.log_activity(
                f"Changes detected: {changes.get('summary', {})}",
                {"file": Path(current_file).name}
            )
            
            # Call the callback if changes are detected and callback is set
            if changes and self.on_changes_detected:
                try:
                    filename = Path(current_file).name
                    await self.on_changes_detected(filename, changes)
                except Exception as e:
                    logger.error(f"Error calling changes callback: {e}")
            
            return changes
            
        except Exception as e:
            logger.error(f"Error comparing files: {e}")
            return None
    
    async def _start_continuous_monitoring(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Start continuous monitoring of Excel files
        
        Args:
            task: Task configuration
            
        Returns:
            Monitoring start confirmation
        """
        try:
            if self.is_monitoring:
                return {
                    "success": True,
                    "message": "Monitoring already active",
                    "agent_id": self.agent_id
                }
            
            self.is_monitoring = True
            self.monitoring_interval = task.get("interval", 60)
            
            # Start monitoring in background
            asyncio.create_task(self._continuous_monitoring_loop())
            
            self.update_status("monitoring")
            self.log_activity("Started continuous monitoring")
            
            return {
                "success": True,
                "message": "Continuous monitoring started",
                "interval": self.monitoring_interval,
                "agent_id": self.agent_id
            }
            
        except Exception as e:
            logger.error(f"Error starting continuous monitoring: {e}")
            raise
    
    async def _continuous_monitoring_loop(self):
        """Background loop for continuous monitoring"""
        try:
            while self.is_monitoring:
                await self._monitor_once({"operation": "monitor_once"})
                await asyncio.sleep(self.monitoring_interval)
                
        except Exception as e:
            logger.error(f"Error in continuous monitoring loop: {e}")
            self.is_monitoring = False
            self.update_status("error")
    
    async def _stop_monitoring(self) -> Dict[str, Any]:
        """
        Stop continuous monitoring
        
        Returns:
            Stop confirmation
        """
        self.is_monitoring = False
        self.update_status("idle")
        self.log_activity("Stopped continuous monitoring")
        
        return {
            "success": True,
            "message": "Monitoring stopped",
            "agent_id": self.agent_id
        }
    
    async def _compare_specific_files(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compare two specific files
        
        Args:
            task: Task with file paths
            
        Returns:
            Comparison results
        """
        try:
            current_file = task.get("current_file")
            previous_file = task.get("previous_file")
            
            if not current_file or not previous_file:
                raise ValueError("Both current_file and previous_file must be specified")
            
            changes = await self._compare_files(current_file, previous_file)
            
            return {
                "success": True,
                "changes": changes,
                "agent_id": self.agent_id
            }
            
        except Exception as e:
            logger.error(f"Error comparing specific files: {e}")
            raise
    
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Get the capabilities of this agent
        
        Returns:
            Agent capabilities
        """
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "type": "monitoring",
            "capabilities": [
                "excel_file_monitoring",
                "change_detection",
                "file_comparison",
                "continuous_monitoring",
                "change_reporting"
            ],
            "supported_operations": [
                "monitor_once",
                "start_monitoring",
                "stop_monitoring",
                "compare_files"
            ],
            "supported_file_types": [".xlsx", ".xls"],
            "features": {
                "quick_change_detection": True,
                "detailed_change_analysis": True,
                "continuous_monitoring": True,
                "change_reporting": True
            }
        }
    
    async def backup_current_to_previous(self, filename: str) -> bool:
        """
        Backup current file to previous directory
        
        Args:
            filename: Name of file to backup
            
        Returns:
            True if successful
        """
        success = self.storage_manager.copy_current_to_previous(filename)
        if success:
            self.log_activity(f"Backed up file to previous: {filename}")
        return success
