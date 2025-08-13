"""
Test cases for the Excel Change Detection System
"""
import unittest
import asyncio
import pandas as pd
from pathlib import Path
import sys

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.core import ExcelProcessor, ChangeDetector, StorageManager
from src.agents import ExcelMonitorAgent, ChangeAnalyzerAgent

class TestExcelProcessor(unittest.TestCase):
    """Test cases for ExcelProcessor"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.processor = ExcelProcessor()
        
        # Create test data
        self.test_data = pd.DataFrame({
            'ID': [1, 2, 3],
            'Name': ['Alice', 'Bob', 'Charlie'],
            'Amount': [100, 200, 300]
        })
    
    def test_excel_processor_initialization(self):
        """Test Excel processor initialization"""
        self.assertIsInstance(self.processor, ExcelProcessor)
    
    def test_validate_excel_structure(self):
        """Test Excel structure validation"""
        result = self.processor.validate_excel_structure(self.test_data)
        self.assertTrue(result['is_valid'])
        self.assertEqual(result['info']['total_rows'], 3)
        self.assertEqual(result['info']['total_columns'], 3)

class TestChangeDetector(unittest.TestCase):
    """Test cases for ChangeDetector"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.detector = ChangeDetector()
        
        # Create test DataFrames
        self.df1 = pd.DataFrame({
            'ID': [1, 2, 3],
            'Name': ['Alice', 'Bob', 'Charlie'],
            'Amount': [100, 200, 300]
        })
        
        self.df2 = pd.DataFrame({
            'ID': [1, 2, 3, 4],
            'Name': ['Alice', 'Bob', 'Charlie', 'David'],
            'Amount': [100, 250, 300, 400]  # Bob's amount changed
        })
    
    def test_change_detector_initialization(self):
        """Test change detector initialization"""
        self.assertIsInstance(self.detector, ChangeDetector)
    
    def test_detect_changes(self):
        """Test change detection"""
        changes = self.detector.detect_changes(self.df2, self.df1, key_column='ID')
        
        self.assertIn('summary', changes)
        self.assertIn('added_rows', changes)
        self.assertIn('modified_rows', changes)
        
        # Should detect one added row (David) and one modified row (Bob)
        summary = changes['summary']
        self.assertEqual(summary['total_added'], 1)
        self.assertEqual(summary['total_modified'], 1)
    
    def test_quick_change_check(self):
        """Test quick change detection"""
        has_changes = self.detector.quick_change_check(self.df2, self.df1)
        self.assertTrue(has_changes)
        
        no_changes = self.detector.quick_change_check(self.df1, self.df1)
        self.assertFalse(no_changes)

class TestStorageManager(unittest.TestCase):
    """Test cases for StorageManager"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.storage = StorageManager("./test_data")
    
    def test_storage_manager_initialization(self):
        """Test storage manager initialization"""
        self.assertIsInstance(self.storage, StorageManager)
        self.assertTrue(self.storage.current_path.exists())
        self.assertTrue(self.storage.previous_path.exists())

class TestAgents(unittest.TestCase):
    """Test cases for Agents"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.monitor_agent = ExcelMonitorAgent()
        # Don't initialize analyzer agent in tests to avoid API calls
    
    def test_monitor_agent_initialization(self):
        """Test monitor agent initialization"""
        self.assertIsInstance(self.monitor_agent, ExcelMonitorAgent)
        self.assertEqual(self.monitor_agent.agent_id, "excel_monitor_001")
    
    def test_monitor_agent_capabilities(self):
        """Test monitor agent capabilities"""
        capabilities = self.monitor_agent.get_capabilities()
        self.assertIn('excel_file_monitoring', capabilities['capabilities'])
        self.assertIn('change_detection', capabilities['capabilities'])
    
    async def test_monitor_agent_health_check(self):
        """Test monitor agent health check"""
        health = await self.monitor_agent.health_check()
        self.assertTrue(health['healthy'])
        self.assertEqual(health['agent_id'], "excel_monitor_001")

if __name__ == '__main__':
    # Run async tests
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Run async tests separately
    async def run_async_tests():
        test_case = TestAgents()
        test_case.setUp()
        await test_case.test_monitor_agent_health_check()
        print("Async tests completed")
    
    loop.run_until_complete(run_async_tests())
    loop.close()
