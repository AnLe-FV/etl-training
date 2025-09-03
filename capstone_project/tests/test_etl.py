import unittest
import os
import sys
import tempfile
import shutil
import logging
import pandas as pd
from unittest.mock import Mock, patch
from pathlib import Path
import json

import yaml

# Thêm thư mục gốc của dự án vào PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Import các module cần thiết từ dự án
from capstone_project.etl import ETLController
from capstone_project.config_manager import ETLConfig
from capstone_project.utils.logging_config import config_logging

class MockConfig:
    """Class giả lập ETLConfig để cung cấp cài đặt test."""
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

class TestETLController(unittest.TestCase):

    def setUp(self):
        """Thiết lập môi trường test trước mỗi test case."""
        self.test_dir = tempfile.mkdtemp()
        self.log_path = os.path.join(self.test_dir, "test_log.log")
        
        self.logger = config_logging(
            log_file_name="test_log.log", # must match log_path above
            log_dir=self.test_dir,
            log_level=logging.DEBUG
        )
        for handler in self.logger.handlers:
            if isinstance(handler, logging.FileHandler) and handler.baseFilename == self.log_path:
                self.logger.removeHandler(handler)
        file_handler = logging.FileHandler(self.log_path)
        file_handler.setLevel(logging.DEBUG)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        self.logger.propagate = False

        # Tạo file cấu hình giả lập
        self.config_path = os.path.join(self.test_dir, "etl_config.yaml")
        
        self.test_config_settings = {
            "logging": {
                "log_file_name": "test_log.log",
                "log_dir": self.test_dir,
                "log_level": "DEBUG"
            },
            "extractor": {
                "sales_file_path": "/mock/sales.csv",
                "openlibrary_subjects_api_url": "http://mock-openlibrary.com/subjects/",
                "openlibrary_authors_api_url": "http://mock-openlibrary.com/authors/",
                "api_timeout_seconds": 5,
                "subject_categories": ["test_subject"],
                "api_limit_per_subject": 1
            },
            "loader": {
                "output_csv_path": os.path.join(self.test_dir, "output.csv"),
                "load_db_path": os.path.join(self.test_dir, "test.db")
            },
            "pipeline_control": {
                "api_retries": 1,
                "api_retry_delay_seconds": 0.1
            }
        }
        #self.mock_config = MockConfig(self.test_config_settings)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.test_config_settings, f, default_flow_style=False, sort_keys=False)

    def tearDown(self):
        """Dọn dẹp môi trường test sau mỗi test case."""
        shutil.rmtree(self.test_dir)
        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)
        logging.shutdown()
        
    @patch('capstone_project.etl.SubjectAPIExtractor')
    @patch('capstone_project.etl.AuthorAPIExtractor')
    @patch('capstone_project.etl.SalesCsvExtractor')
    @patch('capstone_project.etl.ETLTransformer')
    @patch('capstone_project.etl.DbLoader')
    def test_full_pipeline_success(self, MockSubjectAPIExtractor, MockAuthorAPIExtractor, MockSalesCsvExtractor, MockETLTransformer, MockDbLoader):
        """Test thành công toàn bộ luồng Extract -> Transform -> Load."""
        
        # 1. Thiết lập hành vi trả về của các mock Extractor
        mock_books_df = pd.DataFrame({'book_key': ['OL1W'], 'title': ['Test Book'], 'subject_name': ['test_subject']})
        mock_authors_df_init = pd.DataFrame({'author_key': ['/authors/OL1A'], 'book_key': ['/works/OL1W']})
        mock_authors_bio_df = pd.DataFrame({'author_key': ['OL1A'], 'author_name': ['Test Author']})
        mock_sales_df = pd.DataFrame({'book_key': ['OL1W'], 'amount_sold': [10], 'price': [100.0]})

        MockSubjectAPIExtractor.return_value.extract.return_value = (mock_books_df, mock_authors_df_init)
        MockAuthorAPIExtractor.return_value.extract.return_value = mock_authors_bio_df
        MockSalesCsvExtractor.return_value.extract.return_value = mock_sales_df
        
        # 2. Thiết lập hành vi trả về của mock Transformer
        mock_final_data_for_db = {
            "Books": pd.DataFrame({'book_key': ['OL1W']}),
            "Authors": pd.DataFrame({'author_key': ['OL1A']}),
            "Genres": pd.DataFrame({'genre_id': [1], 'genre_name': ['test_subject']}),
            "BookAuthors": pd.DataFrame({'book_key': ['OL1W'], 'author_key': ['OL1A']}),
            "Sales": pd.DataFrame({'book_key': ['OL1W'], 'total_revenue': [1000.0]})
        }
        MockETLTransformer.return_value.transform.return_value = mock_final_data_for_db
        
        #print(f"--- DEBUG---, call ETL within TEST SUCCESS")
        # 3. Khởi tạo và chạy ETLController
        controller = ETLController(self.config_path)
        # self added 
        controller.subject_api_extractor = MockSubjectAPIExtractor()
        controller.author_api_extractor = MockAuthorAPIExtractor()
        controller.sales_csv_extractor = MockSalesCsvExtractor()
        controller.elt_transformer = MockETLTransformer()
        controller.db_loader = MockDbLoader()
        controller.logger = self.logger # must set
        #
        controller.run_etl()
        
        # 4. Khẳng định các mock đã được gọi đúng
        MockSubjectAPIExtractor.return_value.extract.assert_called_once()
        MockAuthorAPIExtractor.return_value.extract.assert_called_once()
        MockSalesCsvExtractor.return_value.extract.assert_called_once()
        MockETLTransformer.return_value.transform.assert_called_once()
        MockDbLoader.return_value.load.assert_called_once_with(mock_final_data_for_db)
        
        # Khẳng định log thành công cuối cùng
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            # print(f"--- DEBUG---, mock testing within Test success, {log_content}" )
            # print(f"--- DEBUG---ENDING --- !!!!!!!!!!!!!" )
            self.assertIn("---- Quy trình ETL hoàn tất thành công!----", log_content)


    @patch('capstone_project.etl.SubjectAPIExtractor')
    @patch('capstone_project.etl.AuthorAPIExtractor')
    @patch('capstone_project.etl.SalesCsvExtractor')
    @patch('capstone_project.etl.ETLTransformer')
    @patch('capstone_project.etl.DbLoader')
    def test_extract_subject_api_fail_abort(self, MockSubjectAPIExtractor, MockAuthorAPIExtractor, MockSalesCsvExtractor, MockETLTransformer, MockDbLoader):
        """Test luồng khi trích xuất Subjects API gặp lỗi nghiêm trọng, pipeline sẽ dừng."""
        
        # Thiết lập mock SubjectAPIExtractor để raise Exception
        MockSubjectAPIExtractor.return_value.extract.side_effect = Exception("Test: Subject API failed critically.")
        
        # Các mock khác trả về DataFrame rỗng (để không gây lỗi)
        MockAuthorAPIExtractor.return_value.extract.return_value = pd.DataFrame()
        MockSalesCsvExtractor.return_value.extract.return_value = pd.DataFrame()

        # Khởi tạo và chạy ETLController
        controller = ETLController(self.config_path)
        controller.logger = self.logger
        controller.run_etl()
        
        # Khẳng định các bước sau không được gọi
        MockETLTransformer.return_value.transform.assert_not_called()
        MockDbLoader.return_value.load.assert_not_called()
        
        # Khẳng định log lỗi và dừng
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            #self.assertIn("Lỗi nghiêm trọng khi trích xuất từ Subject API", log_content)
            self.assertIn("Dừng quy trình ETL.", log_content)
    
    @patch('capstone_project.etl.SubjectAPIExtractor')
    @patch('capstone_project.etl.AuthorAPIExtractor')
    @patch('capstone_project.etl.SalesCsvExtractor')
    @patch('capstone_project.etl.ETLTransformer')
    @patch('capstone_project.etl.DbLoader')
    def test_transform_fail_abort(self, MockSubjectAPIExtractor, MockAuthorAPIExtractor, MockSalesCsvExtractor, MockETLTransformer, MockDbLoader):
        """Test luồng khi bước Transform gặp lỗi nghiêm trọng, pipeline sẽ dừng."""
        
        # Thiết lập các mock Extractor thành công
        MockSubjectAPIExtractor.return_value.extract.return_value = (pd.DataFrame({'book_key': ['OL1W']}), pd.DataFrame({'author_key': ['/authors/OL1A']}))
        MockAuthorAPIExtractor.return_value.extract.return_value = pd.DataFrame({'author_key': ['OL1A']})
        MockSalesCsvExtractor.return_value.extract.return_value = pd.DataFrame({'book_key': ['OL1W'], 'amount_sold': [10]})
        
        # Thiết lập mock Transformer để raise Exception
        MockETLTransformer.return_value.transform.side_effect = Exception("Test: Transformer logic failed.")
        
        # Khởi tạo và chạy ETLController
        controller = ETLController(self.config_path)
        controller.subject_api_extractor = MockSubjectAPIExtractor()
        controller.elt_transformer = MockETLTransformer()
        controller.logger = self.logger
        controller.run_etl()
        
        # Khẳng định Loader không được gọi
        MockDbLoader.return_value.load.assert_not_called()
        
        # Khẳng định log lỗi và dừng
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Lỗi nghiêm trọng khi transform data", log_content)
            self.assertIn("Dừng quy trình ETL.", log_content)
            
    @patch('capstone_project.etl.SubjectAPIExtractor')
    @patch('capstone_project.etl.AuthorAPIExtractor')
    @patch('capstone_project.etl.SalesCsvExtractor')
    @patch('capstone_project.etl.ETLTransformer')
    @patch('capstone_project.etl.DbLoader')
    def test_load_db_fail_abort(self, MockSubjectAPIExtractor, MockAuthorAPIExtractor, MockSalesCsvExtractor, MockETLTransformer, MockDbLoader):
        """Test luồng khi bước Load DB gặp lỗi nghiêm trọng, pipeline sẽ dừng."""
        
        # Thiết lập các mock Extractor và Transformer thành công
        MockSubjectAPIExtractor.return_value.extract.return_value = (pd.DataFrame({'book_key': ['OL1W']}), pd.DataFrame({'author_key': ['/authors/OL1A']}))
        MockAuthorAPIExtractor.return_value.extract.return_value = pd.DataFrame({'author_key': ['OL1A']})
        MockSalesCsvExtractor.return_value.extract.return_value = pd.DataFrame({'book_key': ['OL1W'], 'amount_sold': [10]})
        
        MockETLTransformer.return_value.transform.return_value = {"Sales": pd.DataFrame()} # Trả về một dictionary hợp lệ
        
        # Thiết lập mock DbLoader để raise Exception
        MockDbLoader.return_value.load.side_effect = Exception("Test: DB Loader failed.")
        
        # Khởi tạo và chạy ETLController
        controller = ETLController(self.config_path)
        controller.subject_api_extractor = MockSubjectAPIExtractor()
        controller.db_loader = MockDbLoader()
        controller.logger = self.logger
        controller.run_etl()
        
        # Khẳng định log lỗi và dừng
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Lỗi nghiêm trọng khi load dữ liệu vào Database", log_content)
            self.assertIn("Dừng quy trình ETL.", log_content)

if __name__ == '__main__':
    unittest.main()