# module8/capstone_project/tests/test_subject_extractor.py

import unittest
import os
import sys
import tempfile
import shutil
import logging
import json
import pandas as pd
import requests
import responses # Import thư viện responses
import datetime

# Thêm thư mục gốc của dự án vào PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))) 

from capstone_project.extractors.subject_api_extractor import SubjectAPIExtractor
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

class TestSubjectAPIExtractor(unittest.TestCase):

    def setUp(self):
        """Thiết lập môi trường test trước mỗi test case."""
        self.test_dir = tempfile.mkdtemp()
        self.log_path = os.path.join(self.test_dir, "test.log")
        
        # Cấu hình logger cho môi trường test
        self.logger = config_logging(
            log_file_name="test_log.log",
            log_dir=self.test_dir,
            log_level=logging.DEBUG
        )
        # Đảm bảo logger chỉ có một handler duy nhất cho mỗi test run
        for handler in self.logger.handlers:
            if isinstance(handler, logging.FileHandler) and handler.baseFilename == self.log_path:
                self.logger.removeHandler(handler)
        file_handler = logging.FileHandler(self.log_path)
        file_handler.setLevel(logging.DEBUG)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        self.logger.propagate = False # Ngăn không cho log lên root logger

        # Cấu hình mẫu cho test
        self.test_config_settings = {
            "extractor": {
                "openlibrary_subjects_api_url": "http://mock-openlibrary.com/subjects/",
                "api_timeout_seconds": 5,
                # --- THAY ĐỔI Ở ĐÂY: 20 thể loại ---
                "subject_categories": [f"test_category_{i}" for i in range(1, 21)], 
                "api_limit_per_subject": 10 # --- THAY ĐỔI Ở ĐÂY: limit 10 ---
            },
            "pipeline_control": {
                "api_retries": 1, 
                "api_retry_delay_seconds": 0.01 # Giảm delay để test nhanh
            }
        }
        self.mock_config = MockConfig(self.test_config_settings)
        self.extractor = SubjectAPIExtractor(self.mock_config, self.logger)

    def tearDown(self):
        """Dọn dẹp môi trường test sau mỗi test case."""
        shutil.rmtree(self.test_dir)
        # Đảm bảo loại bỏ các handler của logger để không bị trùng lặp giữa các test
        for handler in self.logger.handlers[:]: 
            handler.close()
            self.logger.removeHandler(handler)
        logging.shutdown() 

    @responses.activate
    def test_extract_success(self):
        """Test trường hợp trích xuất thành công nhiều thể loại."""
        
        num_subjects = len(self.extractor.config.get('extractor.subject_categories'))
        api_limit = self.extractor.config.get('extractor.api_limit_per_subject')

        # --- THAY ĐỔI Ở ĐÂY: Vòng lặp để tạo 20 phản hồi API ---
        for i in range(1, num_subjects + 1):
            subject_name = f"test_category_{i}"
            mock_subject_url = f"{self.extractor.base_url}{subject_name}.json?limit={api_limit}"
            
            # Tạo danh sách sách giả lập cho mỗi phản hồi
            mock_works = []
            for j in range(api_limit):
                mock_works.append({
                    "key": f"/works/OL{i}{j}W", 
                    "title": f"Book {i}-{j}", 
                    "edition_count": 10 + j, 
                    "first_publish_year": 2000 + j,
                    "authors": [{"key": f"/authors/OL{i}{j}A", "name": f"Author {i}-{j}"}]
                })

            responses.add(
                responses.GET,
                mock_subject_url,
                json={
                    "name": subject_name,
                    "works": mock_works
                },
                status=200
            )
        # --------------------------------------------------------

        books_df, authors_df = self.extractor.extract(limit=10) # extract() sẽ gọi _extract_all_subjects
        
        self.assertIsInstance(books_df, pd.DataFrame)
        self.assertIsInstance(authors_df, pd.DataFrame)
        
        # --- THAY ĐỔI Ở ĐÂY: Kiểm tra số lượng bản ghi mong đợi ---
        # Tổng số sách mong đợi = số thể loại * limit_per_subject
        expected_total_books = num_subjects * api_limit
        expected_total_authors = num_subjects * api_limit # Mặc định mỗi sách 1 tác giả và không trùng lặp trong test này

        self.assertEqual(len(books_df), expected_total_books) 
        self.assertEqual(len(authors_df), expected_total_authors) 

        # Kiểm tra nội dung DataFrame (ví dụ kiểm tra một cuốn sách và tác giả cuối cùng)
        self.assertIn(f"Book {num_subjects}-{api_limit-1}", books_df["title"].values)
        self.assertIn(f"Author {num_subjects}-{api_limit-1}", authors_df["author_name"].values)
        self.assertIn(f"/works/OL{num_subjects}{api_limit-1}W", books_df["book_key"].values)


    @responses.activate
    def test_extract_api_connection_error_and_retry(self):
        """Test lỗi kết nối API với retry."""
        # Chỉ test với một thể loại đơn giản để giảm phức tạp
        self.test_config_settings["extractor"]["subject_categories"] = ["error_test_cat"]
        self.mock_config = MockConfig(self.test_config_settings)
        self.extractor = SubjectAPIExtractor(self.mock_config, self.logger)

        mock_subject_url = f"{self.extractor.base_url}error_test_cat.json?limit={self.extractor.config.get('extractor.api_limit_per_subject')}"
        
        responses.add(
            responses.GET,
            mock_subject_url,
            body=requests.exceptions.ConnectionError("Test Connection Error"),
            status=200, 
        )
        self.extractor.max_retries = 2
        self.extractor.retry_delay = 0.01 

        books_df, authors_df = self.extractor.extract(limit=3) # KHÔNG CÒN with self.assertRaises

        self.assertTrue(books_df.empty) # Kiểm tra DF rỗng
        self.assertTrue(authors_df.empty) # Kiểm tra DF rỗng

        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Connection/ timeout API error", log_content)
            self.assertIn(f"Call API thất bại sau {self.extractor.max_retries} lần thử", log_content)
            self.assertIn("Lỗi khi trích xuất dữ liệu cho thể loại \'error_test_cat\': Test Connection Error", log_content)


    @responses.activate
    def test_extract_api_http_error_404(self):
        """Test lỗi HTTP 404 (Client Error) từ API."""
        self.test_config_settings["extractor"]["subject_categories"] = ["error_test_cat_404"]
        self.mock_config = MockConfig(self.test_config_settings)
        self.extractor = SubjectAPIExtractor(self.mock_config, self.logger)

        mock_subject_url = f"{self.extractor.base_url}error_test_cat_404.json?limit={self.extractor.config.get('extractor.api_limit_per_subject')}"
        
        responses.add(
            responses.GET,
            mock_subject_url,
            json={"error": "Not Found"},
            status=404
        )
        self.extractor.max_retries = 1 

        books_df, authors_df = self.extractor.extract(limit=4) # KHÔNG CÒN with self.assertRaises

        self.assertTrue(books_df.empty) # Kiểm tra DF rỗng
        self.assertTrue(authors_df.empty) # Kiểm tra DF rỗng
        
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Lỗi HTTP từ API cho", log_content)
            self.assertIn("Lỗi client (4xx) không thể recover. Dừng retry.", log_content)
            self.assertIn("Lỗi khi trích xuất dữ liệu cho thể loại \'error_test_cat_404\': 404 Client Error", log_content)
            self.assertNotIn("Retrying API call", log_content)


    @responses.activate
    def test_extract_api_invalid_json(self):
        """Test phản hồi API trả về JSON không hợp lệ."""
        self.test_config_settings["extractor"]["subject_categories"] = ["invalid_json_cat"]
        self.mock_config = MockConfig(self.test_config_settings)
        self.extractor = SubjectAPIExtractor(self.mock_config, self.logger)

        mock_subject_url = f"{self.extractor.base_url}invalid_json_cat.json?limit={self.extractor.config.get('extractor.api_limit_per_subject')}"
        
        responses.add(
            responses.GET,
            mock_subject_url,
            body="<html>Invalid JSON</html>",
            status=200
        )
        self.extractor.max_retries = 1 

        books_df, authors_df = self.extractor.extract(limit = 3) # KHÔNG CÒN with self.assertRaises

        self.assertTrue(books_df.empty) # Kiểm tra DF rỗng
        self.assertTrue(authors_df.empty) # Kiểm tra DF rỗng

        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Lỗi parse JSON từ API response", log_content)
            self.assertIn("Lỗi khi trích xuất dữ liệu cho thể loại \'invalid_json_cat\': Expecting value", log_content)



    @responses.activate
    def test_extract_no_subject_categories_configured(self):
        """Test trường hợp không có thể loại nào được cấu hình."""
        self.test_config_settings["extractor"]["subject_categories"] = [] 
        self.mock_config = MockConfig(self.test_config_settings) 
        self.extractor = SubjectAPIExtractor(self.mock_config, self.logger) 

        books_df, authors_df = self.extractor.extract(limit=2)
        
        self.assertTrue(books_df.empty)
        self.assertTrue(authors_df.empty)
        
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Không có thể loại nào được cấu hình để trích xuất từ Open Library API", log_content)

    @responses.activate
    def test_extract_single_subject_api_error_continue_loop(self):
        """
        Test khi một thể loại gặp lỗi API, nhưng các thể loại khác vẫn được xử lý.
        """
        # --- THAY ĐỔI Ở ĐÂY: 2 thể loại, 1 lỗi, 1 thành công ---
        self.test_config_settings["extractor"]["subject_categories"] = ["error_category", "test_category_success"]
        self.test_config_settings["extractor"]["api_limit_per_subject"] = 1 # Để đơn giản test này
        self.mock_config = MockConfig(self.test_config_settings)
        self.extractor = SubjectAPIExtractor(self.mock_config, self.logger)
        
        # Giả lập lỗi cho thể loại đầu tiên
        responses.add(
            responses.GET,
            f"{self.extractor.base_url}error_category.json?limit=1", # Cần dùng base_url từ extractor
            status=500, 
            json={"error": "Server error"},
        )
        # Giả lập thành công cho thể loại thứ hai
        responses.add(
            responses.GET,
            f"{self.extractor.base_url}test_category_success.json?limit=1", # Cần dùng base_url từ extractor
            json={
                "name": "test_category_success",
                "works": [{"key": "/works/OL3W", "title": "Successful Book", "authors": [{"key": "/authors/OL3A", "name": "Success Author"}]}]
            },
            status=200
        )

        books_df, authors_df = self.extractor.extract(limit=3)

        self.assertIsInstance(books_df, pd.DataFrame)
        self.assertIsInstance(authors_df, pd.DataFrame)
        self.assertEqual(len(books_df), 1) # Chỉ 1 sách từ thể loại thành công
        self.assertIn("Successful Book", books_df["title"].values)
        
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Lỗi khi trích xuất thể loại 'error_category'", log_content)
            self.assertIn("500 Server Error", log_content)
            self.assertIn("Đã trích xuất 1 sách và 1 tác giả cho 'test_category_success'", log_content)


if __name__ == '__main__':
    # Dọn dẹp handler của root logger trước khi chạy test để tránh log trùng lặp
    for handler in logging.root.handlers[:]:
        if isinstance(handler, logging.FileHandler):
            logging.root.removeHandler(handler)
    
    # Chạy tất cả các test
    unittest.main(argv=['first-arg-is-ignored'], exit=False)