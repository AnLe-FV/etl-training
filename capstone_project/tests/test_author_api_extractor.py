# etl_project/tests/test_author_api_extractor.py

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
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Import các module cần thiết từ dự án
from capstone_project.extractors.author_api_extractor import AuthorAPIExtractor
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

class TestAuthorAPIExtractor(unittest.TestCase):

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
        self.logger.propagate = False

        # Cấu hình mẫu cho test
        self.test_config_settings = {
            "extractor": {
                "openlibrary_authors_api_url": "http://mock-openlibrary.com/authors/",
                "api_timeout_seconds": 5,
            },
            "pipeline_control": {
                "api_retries": 3,
                "api_retry_delay_seconds": 0.01
            }
        }
        self.mock_config = MockConfig(self.test_config_settings)
        self.extractor = AuthorAPIExtractor(self.mock_config, self.logger)

    def tearDown(self):
        """Dọn dẹp môi trường test sau mỗi test case."""
        shutil.rmtree(self.test_dir)
        for handler in self.logger.handlers[:]:
            handler.close()
            self.logger.removeHandler(handler)
        logging.shutdown()

    @responses.activate
    def test_extract_success(self):
        """Test trường hợp trích xuất thành công một danh sách tác giả."""
        test_author_keys = ["OL1A", "OL2A"]
        
        # Giả lập phản hồi thành công cho tác giả 1
        responses.add(
            responses.GET,
            "http://mock-openlibrary.com/authors/OL1A.json",
            json={
                "key": "/authors/OL1A",
                "name": "Author 1",
                "birth_date": "1900-01-01"
            },
            status=200
        )
        # Giả lập phản hồi thành công cho tác giả 2
        responses.add(
            responses.GET,
            "http://mock-openlibrary.com/authors/OL2A.json",
            json={
                "key": "/authors/OL2A",
                "name": "Author 2",
                "bio": "A famous writer.",
                "wikipedia_url": "https://en.wikipedia.org/wiki/Author_2"
            },
            status=200
        )

        authors_df = self.extractor.extract(test_author_keys)
        
        self.assertIsInstance(authors_df, pd.DataFrame)
        self.assertEqual(len(authors_df), 2)
        self.assertIn("Author 1", authors_df["author_name"].values)
        self.assertIn("1900-01-01", authors_df["birth_date"].values)
        self.assertIn("/authors/OL2A", authors_df["author_key"].values)

    @responses.activate
    def test_extract_no_keys_provided(self):
        """Test trường hợp danh sách author_keys đầu vào rỗng."""
        authors_df = self.extractor.extract([])

        self.assertTrue(authors_df.empty)
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Không có author_key nào được cung cấp để extract Author Bio info", log_content)

    @responses.activate
    def test_extract_api_connection_error_and_continue(self):
        """Test khi một tác giả gặp lỗi kết nối, extractor sẽ bỏ qua và tiếp tục."""
        test_author_keys = ["OL_ERROR_1", "OL_SUCCESS_1"]
        
        # Giả lập lỗi kết nối cho tác giả đầu tiên
        responses.add(
            responses.GET,
            "http://mock-openlibrary.com/authors/OL_ERROR_1.json",
            body=requests.exceptions.ConnectionError("Test Connection Error"),
            status=200,
        )
        # Giả lập thành công cho tác giả thứ hai
        responses.add(
            responses.GET,
            "http://mock-openlibrary.com/authors/OL_SUCCESS_1.json",
            json={
                "key": "/authors/OL_SUCCESS_1",
                "name": "Successful Author"
            },
            status=200
        )
        self.extractor.max_retries = 2
        self.extractor.retry_delay = 0.01

        authors_df = self.extractor.extract(test_author_keys)

        self.assertIsInstance(authors_df, pd.DataFrame)
        self.assertEqual(len(authors_df), 1) # Chỉ 1 tác giả được trích xuất thành công
        self.assertIn("Successful Author", authors_df["author_name"].values)
        
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Connection/ timeout API error", log_content)
            self.assertIn("Lỗi khi trích xuất nhân khẩu học cho tác giả 'OL_ERROR_1'", log_content)
            self.assertIn("Đã trích xuất thông tin cho tác giả: OL_SUCCESS_1", log_content)

    @responses.activate
    def test_extract_api_http_error_404_and_continue(self):
        """Test khi một tác giả gặp lỗi HTTP 404, extractor sẽ bỏ qua và tiếp tục."""
        test_author_keys = ["OL_ERROR_2", "OL_SUCCESS_2"]
        
        # Giả lập lỗi 404 cho tác giả đầu tiên
        responses.add(
            responses.GET,
            "http://mock-openlibrary.com/authors/OL_ERROR_2.json",
            json={"error": "Not Found"},
            status=404
        )
        # Giả lập thành công cho tác giả thứ hai
        responses.add(
            responses.GET,
            "http://mock-openlibrary.com/authors/OL_SUCCESS_2.json",
            json={
                "key": "/authors/OL_SUCCESS_2",
                "name": "Successful Author 2",
                "bio": {"value": "Bio text"}
            },
            status=200
        )
        self.extractor.max_retries = 1

        authors_df = self.extractor.extract(test_author_keys)

        self.assertEqual(len(authors_df), 1)
        self.assertIn("Successful Author 2", authors_df["author_name"].values)
        
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Lỗi HTTP từ API cho", log_content)
            self.assertIn("Lỗi khi trích xuất nhân khẩu học cho tác giả 'OL_ERROR_2'", log_content)
            self.assertIn("Đã trích xuất thông tin cho tác giả: OL_SUCCESS_2", log_content)

    @responses.activate
    def test_extract_api_invalid_json_and_continue(self):
        """Test khi một tác giả trả về JSON không hợp lệ, extractor sẽ bỏ qua và tiếp tục."""
        test_author_keys = ["OL_ERROR_3", "OL_SUCCESS_3"]
        
        # Giả lập phản hồi không phải JSON cho tác giả đầu tiên
        responses.add(
            responses.GET,
            "http://mock-openlibrary.com/authors/OL_ERROR_3.json",
            body="<html>Invalid JSON</html>",
            status=200
        )
        # Giả lập thành công cho tác giả thứ hai
        responses.add(
            responses.GET,
            "http://mock-openlibrary.com/authors/OL_SUCCESS_3.json",
            json={
                "key": "/authors/OL_SUCCESS_3",
                "name": "Successful Author 3"
            },
            status=200
        )
        self.extractor.max_retries = 1

        authors_df = self.extractor.extract(test_author_keys)

        self.assertEqual(len(authors_df), 1)
        self.assertIn("Successful Author 3", authors_df["author_name"].values)
        
        with open(self.log_path, 'r') as f:
            log_content = f.read()
            self.assertIn("Lỗi parse JSON từ API response", log_content)
            self.assertIn("Lỗi khi trích xuất nhân khẩu học cho tác giả 'OL_ERROR_3'", log_content)
            self.assertIn("Đã trích xuất thông tin cho tác giả: OL_SUCCESS_3", log_content)


if __name__ == '__main__':
    for handler in logging.root.handlers[:]:
        if isinstance(handler, logging.FileHandler):
            logging.root.removeHandler(handler)
    
    unittest.main(argv=['first-arg-is-ignored'], exit=False)