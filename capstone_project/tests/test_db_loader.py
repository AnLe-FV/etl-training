import unittest
import pandas as pd
import tempfile
import os
from unittest.mock import patch, MagicMock

# Add project root to sys.path
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from capstone_project.loaders.db_loader import DbLoader

class DummyLogger:
    def info(self, msg, *args, **kwargs): pass
    def warning(self, msg, *args, **kwargs): pass
    def error(self, msg, *args, **kwargs): pass
    def critical(self, msg, *args, **kwargs): pass
    def debug(self, msg, *args, **kwargs): pass

class TestDbLoader(unittest.TestCase):
    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.config = {
            'loader': {'load_db_path': self.temp_db.name},
            'pipeline_control': {'retry_attempts_load_data': 2, 'delay_load_data': 0}
        }
        self.logger = DummyLogger()
        self.loader = DbLoader(self.config, self.logger)

    def tearDown(self):
        try:
            os.unlink(self.temp_db.name)
        except Exception:
            pass

    @patch('sqlite3.connect')
    def test_create_db_schema_success(self, mock_connect):
        self.loader._create_db_schema(self.temp_db.name)
        mock_connect.assert_called_once()

    def test_create_db_schema_empty_path(self):
        with self.assertRaises(ValueError):
            self.loader._create_db_schema('')

    @patch('sqlite3.connect')
    def test_load_data_to_table_empty_df(self, mock_connect):
        df = pd.DataFrame()
        self.loader._load_data_to_table(df, self.temp_db.name, 'Books')
        mock_connect.assert_not_called() # Không ghi DB nếu df rỗng

    @patch('sqlite3.connect')
    def test_load_data_to_table_success(self, mock_connect):
        df = pd.DataFrame({'book_key': ['b1'], 'title': ['Book1'], 'edition_count': [1], 'first_publish_year': [2000], 'genre_id': [1]})
        self.loader._load_data_to_table(df, self.temp_db.name, 'Books')
        mock_connect.assert_called_once()

    @patch('sqlite3.connect', side_effect=Exception("DB error"))
    def test_load_data_to_table_error(self, mock_connect):
        df = pd.DataFrame({'book_key': ['b1'], 'title': ['Book1'], 'edition_count': [1], 'first_publish_year': [2000], 'genre_id': [1]})
        with self.assertRaises(Exception):
            self.loader._load_data_to_table(df, self.temp_db.name, 'Books')

    @patch('capstone_project.loaders.db_loader.DbLoader._load_data_to_table')
    @patch('capstone_project.loaders.db_loader.DbLoader._create_db_schema')
    def test_load_retry_logic(self, mock_create_schema, mock_load_table):
        mock_load_table.side_effect = [Exception("fail"), None]
        df = pd.DataFrame({'genre_id': [1], 'genre_name': ['Fiction'], 'total_genre_revenue': [100.0]})
        final_data_dict = {'Genres': df}
        #loader = DbLoader(self.config, self.logger)
        self.loader.load(final_data_dict)
        #loader.load(final_data_dict)
        self.assertEqual(mock_load_table.call_count, 2)

    @patch('capstone_project.loaders.db_loader.DbLoader._load_data_to_table')
    @patch('capstone_project.loaders.db_loader.DbLoader._create_db_schema')
    def test_load_empty_df(self, mock_create_schema, mock_load_table):
        df = pd.DataFrame()
        final_data_dict = {'Genres': df}
        self.loader.load(final_data_dict)
        mock_load_table.assert_not_called()

    @patch('capstone_project.loaders.db_loader.DbLoader._load_data_to_table')
    @patch('capstone_project.loaders.db_loader.DbLoader._create_db_schema')
    def test_load_missing_table(self, mock_create_schema, mock_load_table):
        final_data_dict = {} # Không có bảng nào
        self.loader.load(final_data_dict)
        mock_load_table.assert_not_called()

    def test_idempotent_load(self):
        # Kiểm tra gọi load 2 lần không bị trùng lặp dữ liệu
        df = pd.DataFrame({'genre_id': [1], 'genre_name': ['Fiction'], 'total_genre_revenue': [100.0]})
        final_data_dict = {'Genres': df}
        self.loader._create_db_schema(self.temp_db.name)
        self.loader._load_data_to_table(df, self.temp_db.name, 'Genres')
        # Lần 2: dữ liệu không bị nhân đôi (vì đã DELETE ALL trước khi insert)
        self.loader._load_data_to_table(df, self.temp_db.name, 'Genres')
        # Đọc lại từ DB để kiểm tra
        import sqlite3
        with sqlite3.connect(self.temp_db.name) as conn:
            genres = pd.read_sql_query("SELECT * FROM Genres", conn)
        self.assertEqual(len(genres), 1)
        self.assertEqual(genres['genre_name'].iloc[0], 'Fiction')

if __name__ == '__main__':
    unittest.main()