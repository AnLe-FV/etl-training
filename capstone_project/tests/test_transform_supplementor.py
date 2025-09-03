import unittest
import pandas as pd
import sys
import os

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from capstone_project.transformers.etl_supplementor import ETLSupplementor, DataEnricher

class DummyLogger:
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass
    def critical(self, msg): pass

class TestETLSupplementor(unittest.TestCase):
    def setUp(self):
        self.logger = DummyLogger()
        self.config = {}
        self.supplementor = ETLSupplementor(self.config, self.logger)
        self.enricher = DataEnricher(self.config, self.logger)

    def test_add_total_revenue_normal(self):
        df = pd.DataFrame({
            'amount_sold': [10, 5, 0],
            'price': [100.0, 200.0, 50.0]
        })
        result = self.supplementor.add_total_revenue(df)
        self.assertIn('total_revenue', result.columns)
        self.assertEqual(result['total_revenue'].tolist(), [1000.0, 1000.0, 0.0])

    def test_add_total_revenue_missing_columns(self):
        df = pd.DataFrame({
            'amount_sold': [10, 5, 0]
            # thiếu price
        })
        result = self.supplementor.add_total_revenue(df)
        self.assertIn('total_revenue', result.columns)
        self.assertTrue((result['total_revenue'] == 0.0).all())

    def test_add_total_revenue_empty(self):
        df = pd.DataFrame(columns=['amount_sold', 'price'])
        result = self.supplementor.add_total_revenue(df)
        self.assertTrue(result.empty)

    def test_calculate_revenue_by_genre_normal(self):
        df = pd.DataFrame({
            'genre_id': [1, 1, 2],
            'total_revenue': [100.0, 200.0, 300.0]
        })
        result = self.enricher.calculate_revenue_by_genre(df)
        self.assertIn('genre_id', result.columns)
        self.assertIn('total_genre_revenue', result.columns)
        self.assertEqual(result[result['genre_id'] == 1]['total_genre_revenue'].iloc[0], 300.0)
        self.assertEqual(result[result['genre_id'] == 2]['total_genre_revenue'].iloc[0], 300.0)

    def test_calculate_revenue_by_genre_missing_total_revenue(self):
        df = pd.DataFrame({
            'genre_id': [1, 2],
            # thiếu total_revenue
        })
        with self.assertRaises(ValueError):
            self.enricher.calculate_revenue_by_genre(df)

    def test_calculate_revenue_by_genre_empty(self):
        df = pd.DataFrame(columns=['genre_id', 'total_revenue'])
        result = self.enricher.calculate_revenue_by_genre(df)
        self.assertTrue(result.empty)

    def test_add_genre_revenue_normal(self):
        genre_df = pd.DataFrame({'genre_id': [1, 2], 'genre_name': ['Fiction', 'Science']})
        genre_revenue_df = pd.DataFrame({'genre_id': [1, 2], 'total_genre_revenue': [300.0, 400.0]})
        result = self.enricher.add_genre_revenue(genre_df, genre_revenue_df)
        self.assertIn('total_genre_revenue', result.columns)
        self.assertEqual(result[result['genre_id'] == 1]['total_genre_revenue'].iloc[0], 300.0)
        self.assertEqual(result[result['genre_id'] == 2]['total_genre_revenue'].iloc[0], 400.0)

    def test_add_genre_revenue_empty_genre(self):
        genre_df = pd.DataFrame(columns=['genre_id', 'genre_name'])
        genre_revenue_df = pd.DataFrame({'genre_id': [1], 'total_genre_revenue': [300.0]})
        with self.assertRaises(ValueError):
            self.enricher.add_genre_revenue(genre_df, genre_revenue_df)

    def test_add_genre_revenue_empty_genre_revenue(self):
        genre_df = pd.DataFrame({'genre_id': [1, 2], 'genre_name': ['Fiction', 'Science']})
        genre_revenue_df = pd.DataFrame(columns=['genre_id', 'total_genre_revenue'])
        result = self.enricher.add_genre_revenue(genre_df, genre_revenue_df)
        self.assertTrue((result['total_genre_revenue'] == 0.0).all())

    def test_cal_works_count_by_author_normal(self):
        book_author_df = pd.DataFrame({
            'book_key': ['b1', 'b2', 'b3', 'b1'],
            'author_key': ['a1', 'a1', 'a2', 'a2']
        })
        result = self.enricher.cal_works_count_by_author(book_author_df)
        self.assertIn('author_key', result.columns)
        self.assertIn('works_count', result.columns)
        # a1 có 2 book, a2 có 2 book (b1, b3)
        self.assertEqual(result[result['author_key'] == 'a1']['works_count'].iloc[0], 2)
        self.assertEqual(result[result['author_key'] == 'a2']['works_count'].iloc[0], 2)

    def test_cal_works_count_by_author_missing_columns(self):
        book_author_df = pd.DataFrame({
            'book_key': ['b1', 'b2', 'b3']
            # thiếu author_key
        })
        with self.assertRaises(ValueError):
            self.enricher.cal_works_count_by_author(book_author_df)

    def test_cal_works_count_by_author_empty(self):
        book_author_df = pd.DataFrame(columns=['book_key', 'author_key'])
        with self.assertRaises(ValueError):
            self.enricher.cal_works_count_by_author(book_author_df)

    def test_add_works_count_to_author_normal(self):
        author_bio_df = pd.DataFrame({'author_key': ['a1', 'a2'], 'name': ['Author1', 'Author2']})
        author_book_counts = pd.DataFrame({'author_key': ['a1', 'a2'], 'works_count': [2, 3]})
        result = self.enricher.add_works_count_to_author(author_bio_df, author_book_counts)
        self.assertIn('works_count', result.columns)
        self.assertEqual(result[result['author_key'] == 'a1']['works_count'].iloc[0], 2)
        self.assertEqual(result[result['author_key'] == 'a2']['works_count'].iloc[0], 3)

    def test_add_works_count_to_author_empty_author_bio(self):
        author_bio_df = pd.DataFrame(columns=['author_key', 'name'])
        author_book_counts = pd.DataFrame({'author_key': ['a1'], 'works_count': [2]})
        with self.assertRaises(ValueError):
            self.enricher.add_works_count_to_author(author_bio_df, author_book_counts)

    def test_add_works_count_to_author_empty_author_book_counts(self):
        author_bio_df = pd.DataFrame({'author_key': ['a1', 'a2'], 'name': ['Author1', 'Author2']})
        author_book_counts = pd.DataFrame(columns=['author_key', 'works_count'])
        result = self.enricher.add_works_count_to_author(author_bio_df, author_book_counts)
        self.assertTrue((result['works_count'] == 0).all())

if __name__ == '__main__':
    unittest.main()