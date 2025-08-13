"""
Main application for Excel Change Detection Agent
"""
import asyncio
import logging
import sys
from pathlib import Path
from typing import Dict, Any, Optional

# Add src to path for imports
sys.path.append(str(Path(__file__).parent / "src"))

from src.agents import ExcelMonitorAgent, ChangeAnalyzerAgent
from src.config import settings
from src.core import StorageManager

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f"{settings.log_file_path}/excel_agent.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class ExcelChangeDetectionSystem:
    """Main system orchestrating Excel change detection agents"""
    
    def __init__(self):
        """Initialize the Excel Change Detection System"""
        logger.info("Initializing Excel Change Detection System")
        
        try:
            # Validate settings
            settings.validate()
            
            # Initialize agents
            self.monitor_agent = ExcelMonitorAgent()
            self.analyzer_agent = ChangeAnalyzerAgent()
            self.storage_manager = StorageManager()
            
            # System state
            self.is_running = False
            
            logger.info("Excel Change Detection System initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize system: {e}")
            raise
    
    async def start(self):
        """Start the Excel Change Detection System"""
        try:
            logger.info("Starting Excel Change Detection System")
            self.is_running = True
            
            # Display system information
            await self._display_system_info()
            
            # Start interactive mode
            await self._interactive_mode()
            
        except KeyboardInterrupt:
            logger.info("System shutdown requested by user")
        except Exception as e:
            logger.error(f"Error running system: {e}")
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop the Excel Change Detection System"""
        logger.info("Stopping Excel Change Detection System")
        self.is_running = False
        
        # Stop monitoring if active
        if hasattr(self.monitor_agent, 'is_monitoring') and self.monitor_agent.is_monitoring:
            await self.monitor_agent.execute({"operation": "stop_monitoring"})
    
    async def _display_system_info(self):
        """Display system information"""
        print("\n" + "="*60)
        print("Excel Change Detection System")
        print("="*60)
        print(f"Monitor Agent: {self.monitor_agent.name}")
        print(f"Analyzer Agent: {self.analyzer_agent.name}")
        print(f"Current Files Directory: {self.storage_manager.current_path}")
        print(f"Previous Files Directory: {self.storage_manager.previous_path}")
        print(f"Google LLM Available: {self.analyzer_agent.llm_available}")
        print("="*60)
    
    async def _interactive_mode(self):
        """Run interactive mode for user commands"""
        print("\nAvailable Commands:")
        print("1. monitor_once - Check for changes once")
        print("2. start_monitoring - Start continuous monitoring")
        print("3. stop_monitoring - Stop continuous monitoring")
        print("4. analyze_changes - Analyze detected changes")
        print("5. compare_files - Compare specific files")
        print("6. list_files - List current files")
        print("7. backup_to_previous - Backup current file to previous")
        print("8. status - Show agent status")
        print("9. help - Show this help")
        print("10. quit - Exit the system")
        print("\n")
        
        while self.is_running:
            try:
                command = input("Enter command: ").strip().lower()
                
                if command == "quit" or command == "exit":
                    break
                elif command == "1" or command == "monitor_once":
                    await self._handle_monitor_once()
                elif command == "2" or command == "start_monitoring":
                    await self._handle_start_monitoring()
                elif command == "3" or command == "stop_monitoring":
                    await self._handle_stop_monitoring()
                elif command == "4" or command == "analyze_changes":
                    await self._handle_analyze_changes()
                elif command == "5" or command == "compare_files":
                    await self._handle_compare_files()
                elif command == "6" or command == "list_files":
                    await self._handle_list_files()
                elif command == "7" or command == "backup_to_previous":
                    await self._handle_backup_to_previous()
                elif command == "8" or command == "status":
                    await self._handle_status()
                elif command == "9" or command == "help":
                    await self._display_help()
                else:
                    print("Unknown command. Type 'help' for available commands.")
                
                print()  # Add spacing
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Error handling command: {e}")
                print(f"Error: {e}")
    
    async def _handle_monitor_once(self):
        """Handle single monitoring check"""
        print("Checking for changes...")
        
        task = {"operation": "monitor_once"}
        result = await self.monitor_agent.execute(task)
        
        if result.get("success"):
            changes_detected = result.get("changes_detected", False)
            if changes_detected:
                print(f"✓ Changes detected in {result.get('files_with_changes', 0)} files")
                print(f"Total files checked: {result.get('total_files_checked', 0)}")
                
                # Optionally analyze changes automatically
                changes = result.get("changes", [])
                if changes and self.analyzer_agent.llm_available:
                    print("Analyzing changes with Google LLM...")
                    await self._analyze_detected_changes(changes)
            else:
                print("✓ No changes detected")
        else:
            print(f"✗ Error: {result.get('error', 'Unknown error')}")
    
    async def _handle_start_monitoring(self):
        """Handle starting continuous monitoring"""
        interval = input("Enter monitoring interval in seconds (default 60): ").strip()
        if not interval:
            interval = 60
        else:
            try:
                interval = int(interval)
            except ValueError:
                print("Invalid interval. Using default 60 seconds.")
                interval = 60
        
        task = {"operation": "start_monitoring", "interval": interval}
        result = await self.monitor_agent.execute(task)
        
        if result.get("success"):
            print(f"✓ Continuous monitoring started (interval: {interval}s)")
        else:
            print(f"✗ Error: {result.get('error', 'Unknown error')}")
    
    async def _handle_stop_monitoring(self):
        """Handle stopping continuous monitoring"""
        task = {"operation": "stop_monitoring"}
        result = await self.monitor_agent.execute(task)
        
        if result.get("success"):
            print("✓ Monitoring stopped")
        else:
            print(f"✗ Error: {result.get('error', 'Unknown error')}")
    
    async def _handle_analyze_changes(self):
        """Handle change analysis"""
        if not self.analyzer_agent.llm_available:
            print("✗ Google LLM not available for analysis")
            return
        
        # Get recent changes or ask user for input
        print("This would analyze the most recent change detection results.")
        print("For now, run 'monitor_once' first to detect changes.")
    
    async def _handle_compare_files(self):
        """Handle file comparison"""
        current_files = self.storage_manager.list_current_files()
        previous_files = self.storage_manager.list_previous_files()
        
        if not current_files:
            print("No files found in current directory")
            return
        
        if not previous_files:
            print("No files found in previous directory")
            return
        
        print("Current files:")
        for i, file_path in enumerate(current_files):
            print(f"{i+1}. {Path(file_path).name}")
        
        print("\nPrevious files:")
        for i, file_path in enumerate(previous_files):
            print(f"{i+1}. {Path(file_path).name}")
        
        # For simplicity, compare files with same name
        current_file = input("Enter current file name: ").strip()
        previous_file = input("Enter previous file name: ").strip()
        
        current_path = self.storage_manager.get_file_path(current_file, "current")
        previous_path = self.storage_manager.get_file_path(previous_file, "previous")
        
        if not current_path or not previous_path:
            print("One or both files not found")
            return
        
        task = {
            "operation": "compare_files",
            "current_file": current_path,
            "previous_file": previous_path
        }
        
        result = await self.monitor_agent.execute(task)
        
        if result.get("success"):
            changes = result.get("changes", {})
            summary = changes.get("summary", {})
            print(f"✓ Comparison completed:")
            print(f"  Added rows: {summary.get('total_added', 0)}")
            print(f"  Modified rows: {summary.get('total_modified', 0)}")
            print(f"  Deleted rows: {summary.get('total_deleted', 0)}")
            print(f"  Change percentage: {summary.get('change_percentage', 0):.1f}%")
        else:
            print(f"✗ Error: {result.get('error', 'Unknown error')}")
    
    async def _handle_list_files(self):
        """Handle listing files"""
        current_files = self.storage_manager.list_current_files()
        previous_files = self.storage_manager.list_previous_files()
        
        print("Current files:")
        if current_files:
            for file_path in current_files:
                print(f"  - {Path(file_path).name}")
        else:
            print("  (No files)")
        
        print("\nPrevious files:")
        if previous_files:
            for file_path in previous_files:
                print(f"  - {Path(file_path).name}")
        else:
            print("  (No files)")
    
    async def _handle_backup_to_previous(self):
        """Handle backing up current file to previous"""
        current_files = self.storage_manager.list_current_files()
        
        if not current_files:
            print("No files found in current directory")
            return
        
        print("Current files:")
        for i, file_path in enumerate(current_files):
            print(f"{i+1}. {Path(file_path).name}")
        
        filename = input("Enter filename to backup: ").strip()
        
        if filename:
            success = await self.monitor_agent.backup_current_to_previous(filename)
            if success:
                print(f"✓ File backed up: {filename}")
            else:
                print(f"✗ Failed to backup file: {filename}")
    
    async def _handle_status(self):
        """Handle status request"""
        monitor_health = await self.monitor_agent.health_check()
        analyzer_health = await self.analyzer_agent.health_check()
        
        print("System Status:")
        print(f"Monitor Agent: {monitor_health.get('status')} - {'Healthy' if monitor_health.get('healthy') else 'Unhealthy'}")
        print(f"Analyzer Agent: {analyzer_health.get('status')} - {'Healthy' if analyzer_health.get('healthy') else 'Unhealthy'}")
        print(f"Google LLM Available: {self.analyzer_agent.llm_available}")
        print(f"Monitoring Active: {getattr(self.monitor_agent, 'is_monitoring', False)}")
    
    async def _display_help(self):
        """Display help information"""
        print("\nDetailed Command Help:")
        print("1. monitor_once - Performs a single check for changes in Excel files")
        print("2. start_monitoring - Begins continuous monitoring at specified intervals")
        print("3. stop_monitoring - Stops continuous monitoring")
        print("4. analyze_changes - Analyzes detected changes using Google LLM")
        print("5. compare_files - Compare two specific Excel files")
        print("6. list_files - Show all files in current and previous directories")
        print("7. backup_to_previous - Copy a current file to the previous directory")
        print("8. status - Show the health status of all agents")
        print("9. help - Show this help message")
        print("10. quit - Exit the application")
        print("\nTo get started:")
        print("- Place your Excel files in the 'data/current' directory")
        print("- Run 'monitor_once' to check for changes")
        print("- Use 'backup_to_previous' to set up comparison files")
    
    async def _analyze_detected_changes(self, changes_list):
        """Analyze detected changes using the analyzer agent"""
        for changes in changes_list:
            if "changes" in changes or "summary" in changes:
                task = {
                    "operation": "analyze_changes",
                    "changes_data": changes
                }
                
                result = await self.analyzer_agent.execute(task)
                
                if result.get("success"):
                    analysis = result.get("analysis", {})
                    print(f"Analysis for {changes.get('file_name', 'file')}:")
                    print(f"  Key insights: {len(analysis.get('key_insights', []))} found")
                    print(f"  Recommendations: {len(analysis.get('recommendations', []))} found")
                    
                    # Show first insight if available
                    insights = analysis.get('key_insights', [])
                    if insights:
                        print(f"  First insight: {insights[0][:100]}...")
                else:
                    print(f"✗ Analysis failed: {result.get('error', 'Unknown error')}")

async def main():
    """Main entry point"""
    try:
        system = ExcelChangeDetectionSystem()
        await system.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
