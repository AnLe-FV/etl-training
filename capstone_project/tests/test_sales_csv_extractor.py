# etl_project/tests/test_sales_csv_extractor.py

import unittest
import os
import sys
import tempfile
import shutil
import logging
import pandas as pd
from pathlib import Path
import json

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Import modules from the project
from capstone_project.extractors.sales_csv_extractor import SalesCsvExtractor
from capstone_project.config_manager import ETLConfig
from capstone_project.utils.logging_config import config_logging

class MockConfig:
    """Class to mock ETLConfig for testing."""
    def __init__(self, settings: dict):
        self._settings = settings

    def get(self, key_path: str, default=None):
        keys = key_path.split('.')
        current = self._settings
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

class TestSalesCsvExtractor(unittest.TestCase):
    
    def setUp(self):
        """Set up test environment before each test."""
        self.test_dir = tempfile.mkdtemp()
        self.input_dir = os.path.join(self.test_dir, "input")
        Path(self.input_dir).mkdir()
        self.log_path = os.path.join(self.test_dir, "test.log")
        
        # Configure logger for the test environment
        self.logger = config_logging(
            log_file_name="test_log.log",
            log_dir=self.test_dir,
            log_level=logging.DEBUG
        )
        
        # Ensure only one file handler for logging
        for handler in self.logger.handlers:
            if isinstance(handler, logging.FileHandler) and handler.baseFilename == self.log_path:
                self.logger.removeHandler(handler)
        file_handler = logging.FileHandler(self.log_path)
        file_handler.setLevel(logging.DEBUG)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        self.logger.propagate = False

        # Mock configuration settings
        self.test_config_settings = {
            "extractor": {
                "sales_file_path": os.path.join(self.input_dir, "sales_data.csv")
            },
            "pipeline_control": {}
        }
        self.mock_config = MockConfig(self.test_config_settings)

    def tearDown(self):
        """Clean up test environment after each test."""
        shutil.rmtree(self.test_dir)
        for handler in self.logger.handlers[:]:
            handler.close()
            self.logger.removeHandler(handler)
        #shutil.rmtree(self.test_dir)
        logging.shutdown()
    
    def _create_sales_csv(self, file_path, num_records=25, invalid_data=False, empty_file=False):
        """Helper function to create a test sales CSV file."""
        if empty_file:
            with open(file_path, 'w') as f:
                f.write('BookId,Date Sold,Amount Sold,Price\n')
            return
        
        data = {
            'BookId': [f'OL{i}W' for i in range(num_records)],
            'Date Sold': [f'2024-07-{i+1:02}' for i in range(num_records)],
            'Amount Sold': [i+1 for i in range(num_records)],
            'Price': [10.5 * (i+1) for i in range(num_records)]
        }
        if invalid_data:
            data['Amount Sold'][0] = 'not_a_number'
            data['Date Sold'][1] = 'invalid-date'
        
        df = pd.DataFrame(data)
        df.to_csv(file_path, index=False)

    def test_extract_success(self):
        """Test extracting sales data from a valid CSV file with 23 records."""
        self._create_sales_csv(self.test_config_settings["extractor"]["sales_file_path"], num_records=23)
        extractor = SalesCsvExtractor(self.mock_config, self.logger)
        
        df = extractor.extract()
        
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 23)
        self.assertListEqual(list(df.columns), ['BookId', 'Date Sold', 'Amount Sold', 'Price'])
        self.assertIn('OL22W', df['BookId'].values)
        self.assertEqual(df['Amount Sold'].iloc[-1], 23)
        self.assertIn('2024-07-23', df['Date Sold'].values)
    
    def test_extract_file_not_found(self):
        """Test the behavior when the CSV file does not exist."""
        extractor = SalesCsvExtractor(self.mock_config, self.logger)
        
        with self.assertRaises(FileNotFoundError):
            extractor.extract()
        
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("File not found for Sales", log_content)

    def test_extract_empty_file(self):
        """Test the behavior when the CSV file is empty (only header)."""
        self._create_sales_csv(self.test_config_settings["extractor"]["sales_file_path"], empty_file=True)
        extractor = SalesCsvExtractor(self.mock_config, self.logger)
        
        df = extractor.extract()
        self.assertTrue(df.empty)
        self.assertListEqual(list(df.columns), ['BookId', 'Date Sold', 'Amount Sold', 'Price'])
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("File tồn tại nhưng không có dữ liệu", log_content)

    def test_extract_parser_error(self):
        """Test the behavior when the CSV file has a parsing error."""
        file_path = self.test_config_settings["extractor"]["sales_file_path"]
        with open(file_path, 'w') as f:
            f.write("BookId,Date Sold,Amount Sold,Price\n")
            #f.write("OL1W,2024-07-01,10.5,20.0,'extra_column\n") # Malformed data
            f.write('OL1W,2024-07-01,"10.5,20.0\n')  # Unclosed quote to cause ParserError
        
        extractor = SalesCsvExtractor(self.mock_config, self.logger)
        
        with self.assertRaises(pd.errors.ParserError):
            extractor.extract()
            
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Lỗi format dữ liệu của CSV", log_content)

    def test_extract_invalid_file_extension(self):
        """Test the behavior when the file does not have a .csv extension."""
        self.test_config_settings["extractor"]["sales_file_path"] = os.path.join(self.input_dir, "sales_data.txt")
        self._create_sales_csv(self.test_config_settings["extractor"]["sales_file_path"])
        extractor = SalesCsvExtractor(self.mock_config, self.logger)
        
        with self.assertRaises(FileNotFoundError):
            extractor.extract()
        
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("không có đuôi csv", log_content)

if __name__ == '__main__':
    unittest.main()