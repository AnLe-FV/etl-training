import unittest
import pandas as pd
import numpy as np
import logging
import sys
import os

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from capstone_project.transformers.biz_data_preprocessor import DataPreprocessor

class DummyLogger:
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass
    def critical(self, msg): pass
    def debug(self, msg): pass

class TestDataPreprocessor(unittest.TestCase):
    def setUp(self):
        self.logger = DummyLogger()
        self.config = {}
        self.dp = DataPreprocessor(self.config, self.logger)

    def test_validate_schema_missing_column(self):
        df = pd.DataFrame({'a': [1], 'b': [2]})
        required = ['a', 'c']
        types = {'a': 'int64', 'c': 'int64'}
        with self.assertRaises(ValueError):
            self.dp._validate_schema(df, required, types)

    def test_validate_schema_null_column(self):
        df = pd.DataFrame({'a': [1, None], 'b': [2, 3]})
        required = ['a', 'b']
        types = {'a': 'float64', 'b': 'int64'}
        with self.assertRaises(ValueError):
            self.dp._validate_schema(df, required, types)

    def test_validate_schema_mistyped_column(self):
        df = pd.DataFrame({'a': [1], 'b': ['x']})
        required = ['a', 'b']
        types = {'a': 'int64', 'b': 'int64'}
        is_valid, report = self.dp._validate_schema(df, required, types)
        self.assertFalse(is_valid)
        self.assertIn('mistyped_columns', report)
        self.assertIn('b', report['mistyped_columns'])

    def test_validate_range_numeric(self):
        df = pd.DataFrame({'x': [5, 10, 15]})
        ranges = {'x': (6, 20)}
        is_valid, report = self.dp._validate_range(df, ranges)
        self.assertFalse(is_valid)
        self.assertIn('invalid_value_columns', report)
        self.assertIn('x', report['invalid_value_columns'])

    def test_validate_range_date(self):
        df = pd.DataFrame({'d': pd.to_datetime(['2020-01-01', '2030-01-01'])})
        ranges = {'d': (pd.Timestamp('2021-01-01'), pd.Timestamp('2025-01-01'))}
        is_valid, report = self.dp._validate_range(df, ranges)
        self.assertFalse(is_valid)
        self.assertIn('invalid_value_columns', report)
        self.assertIn('d', report['invalid_value_columns'])

    def test_validate_format(self):
        df = pd.DataFrame({'email': ['abc@xyz.com', 'not-an-email']})
        patterns = {'email': r'^\w+@\w+\.\w+$'}
        is_valid, report = self.dp._validate_format(df, patterns)
        self.assertFalse(is_valid)
        self.assertIn('invalid_format_columns', report)
        self.assertIn('email', report['invalid_format_columns'])

    def test_validate_unique(self):
        df = pd.DataFrame({'id': [1, 1, 2]})
        is_valid, report = self.dp._validate_unique(df, ['id'])
        self.assertFalse(is_valid)
        self.assertIn('not_un ique_key_columns', report)
        self.assertIn('id', report['not_un ique_key_columns'])

    def test_parse_various_dates(self):
        df = pd.DataFrame({'birth_date': ['2020-01-01', '300 BC', 'still alive', None]})
        result = self.dp._parse_various_dates(df, ['birth_date'])
        self.assertEqual(result['birth_date'].iloc[0], '2020-01-01')
        self.assertEqual(result['birth_date'].iloc[1], '-300')
        self.assertEqual(result['birth_date'].iloc[2], 'Unknown')
        self.assertEqual(result['birth_date'].iloc[3], 'Unknown')

    def test_clean_and_validate_books(self):
        df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W', '/works/OL2W', ''],
            'title': ['Book1', 'Book2', 'Book2', 'Book4'],
            'edition_count': [1, 2, 2, 3],
            'first_publish_year': [2000, 2025, 2025, 1999],
            'subject_name': ['Fiction', 'Science', 'Science', 'Fiction']
        })
        cleaned, report = self.dp._clean_and_validate_books(df)
        self.assertIsInstance(cleaned, pd.DataFrame)
        self.assertIn('book_key', cleaned.columns)
        self.assertEqual(len(cleaned), 2)  # OL1W, OL2W (duplicate removed, empty removed)
        self.assertFalse(report['unique_validation']['is_valid'])

    def test_create_genres_df(self):
        df = pd.DataFrame({'subject_name': ['Fiction', 'Science', 'Fiction']})
        genres_df, genre_map = self.dp._create_genres_df(df)
        self.assertEqual(len(genres_df), 2)
        self.assertIn('Fiction', genre_map)
        self.assertIn('Science', genre_map)

    def test_add_genreId_to_books(self):
        books = pd.DataFrame({'subject_name': ['Fiction', 'Science']})
        genre_map = {'Fiction': 1, 'Science': 2}
        result = self.dp._add_genreId_to_books(books, genre_map)
        self.assertIn('genre_id', result.columns)
        self.assertNotIn('subject_name', result.columns)
        self.assertListEqual(list(result['genre_id']), [1, 2])

    def test_create_book_authors_df(self):
        df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W', '/works/OL2W', ''],
            'author_key': ['/authors/OL1A', '/authors/OL2A', '/authors/OL2A', '']
        })
        result = self.dp._create_book_authors_df(df)
        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 2)  # OL1W-OL1A, OL2W-OL2A (duplicate removed, empty removed)
        self.assertIn('book_key', result.columns)
        self.assertIn('author_key', result.columns)

    def test_clean_and_validate_sales(self):
        df = pd.DataFrame({
            'BookId': ['/works/OL1W', '/works/OL2W', ''],
            'Date Sold': ['2024-01-01', 'invalid-date', '2024-01-03'],
            'Amount Sold': [10, -5, 20],
            'Price': [100.0, 0.0, 50.0]
        })
        cleaned, report = self.dp._clean_and_validate_sales(df)
        self.assertIsInstance(cleaned, pd.DataFrame)
        self.assertIn('book_key', cleaned.columns)
        self.assertIn('date_sold', cleaned.columns)
        self.assertEqual(len(cleaned), 2)  # empty book_key removed
        self.assertTrue(report['schema_validation']['is_valid'])

if __name__ == '__main__':
    unittest.main()