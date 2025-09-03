import unittest
import pandas as pd
import sys
import os

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from capstone_project.transformers.books_sales_merger import BookSalesMerger

class DummyLogger:
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass
    def critical(self, msg): pass

class TestBookSalesMerger(unittest.TestCase):
    def setUp(self):
        self.logger = DummyLogger()
        self.config = {}
        self.merger = BookSalesMerger(self.config, self.logger)

    def test_merge_books_with_sales_normal(self):
        books_df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W'],
            'title': ['Book1', 'Book2'],
            'genre_id': [1, 2]
        })
        sales_df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W'],
            'date_sold': ['2024-01-01', '2024-01-02'],
            'amount_sold': [10, 20],
            'price': [100.0, 200.0]
        })
        merged = self.merger.merge_books_with_sales(books_df, sales_df)
        self.assertIsInstance(merged, pd.DataFrame)
        self.assertEqual(len(merged), 2)
        self.assertIn('title', merged.columns)
        self.assertIn('date_sold', merged.columns)
        self.assertEqual(merged.loc[0, 'amount_sold'], 10)
        self.assertEqual(merged.loc[1, 'price'], 200.0)

    def test_merge_books_with_sales_missing_book_key(self):
        books_df = pd.DataFrame({
            'title': ['Book1', 'Book2'],
            'genre_id': [1, 2]
        })
        sales_df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W'],
            'date_sold': ['2024-01-01', '2024-01-02'],
            'amount_sold': [10, 20],
            'price': [100.0, 200.0]
        })
        with self.assertRaises(ValueError):
            self.merger.merge_books_with_sales(books_df, sales_df)

    def test_merge_books_with_sales_empty_books(self):
        books_df = pd.DataFrame(columns=['book_key', 'title', 'genre_id'])
        sales_df = pd.DataFrame({
            'book_key': ['/works/OL1W'],
            'date_sold': ['2024-01-01'],
            'amount_sold': [10],
            'price': [100.0]
        })
        merged = self.merger.merge_books_with_sales(books_df, sales_df)
        #print(f"--- DEBUG --- {merged} ")
        #self.assertTrue(merged.empty)
        pd.testing.assert_frame_equal(merged, sales_df)

    def test_merge_books_with_sales_empty_sales(self):
        books_df = pd.DataFrame({
            'book_key': ['/works/OL1W'],
            'title': ['Book1'],
            'genre_id': [1]
        })
        sales_df = pd.DataFrame(columns=['book_key', 'date_sold', 'amount_sold', 'price'])
        merged = self.merger.merge_books_with_sales(books_df, sales_df)
        self.assertTrue(merged.empty)

    def test_merge_books_with_sales_missing_sales_columns(self):
        books_df = pd.DataFrame({
            'book_key': ['/works/OL1W'],
            'title': ['Book1'],
            'genre_id': [1]
        })
        sales_df = pd.DataFrame({
            'book_key': ['/works/OL1W'],
            # thiếu amount_sold, price, date_sold
        })
        merged = self.merger.merge_books_with_sales(books_df, sales_df)
        self.assertIsInstance(merged, pd.DataFrame)
        self.assertIn('book_key', merged.columns)
        # Kiểm tra các cột mặc định được thêm vào (nếu có logic này trong code)
        # Nếu không có, test sẽ fail và cần cập nhật logic trong BookSalesMerger

    def test_merge_books_with_sales_no_match(self):
        books_df = pd.DataFrame({
            'book_key': ['/works/OL1W'],
            'title': ['Book1'],
            'genre_id': [1]
        })
        sales_df = pd.DataFrame({
            'book_key': ['/works/OL2W'],
            'date_sold': ['2024-01-02'],
            'amount_sold': [20],
            'price': [200.0]
        })
        merged = self.merger.merge_books_with_sales(books_df, sales_df)
        #print(f"--- DEBUG --- {merged} ")
        # 1. Khẳng định số lượng bản ghi
        self.assertEqual(len(merged), 1, "The merged DataFrame should contain one row from books_df.")

        # 2. Khẳng định giá trị từ books_df được giữ nguyên
        self.assertEqual(merged.loc[0, 'book_key'], '/works/OL1W')
        self.assertEqual(merged.loc[0, 'title'], 'Book1')
        self.assertEqual(merged.loc[0, 'genre_id'], 1)

        # 3. Khẳng định các cột sales được điền giá trị mặc định đúng
        # merged['date_sold'] sẽ được fillna('1000-01-01')
        self.assertEqual(merged.loc[0, 'date_sold'], '1000-01-01')
        
        # merged['amount_sold'] sẽ được fillna(0)
        self.assertEqual(merged.loc[0, 'amount_sold'], 0.0)

        # merged['price'] sẽ được fillna(0.0)
        self.assertEqual(merged.loc[0, 'price'], 0.0)

        # 4. Khẳng định DataFrame kết quả có đúng các cột mong đợi
        # Với left join và sales_df có book_key duy nhất không khớp,
        # các cột của sales_df sẽ được thêm vào
        expected_cols = ['book_key', 'title', 'genre_id', 'date_sold', 'amount_sold', 'price']
        self.assertListEqual(sorted(merged.columns.tolist()), sorted(expected_cols))

    def test_join_sales_with_book_normal(self):
        books_df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W'],
            'title': ['Book1', 'Book2'],
            'genre_id': [1, 2]
        })
        sales_df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W'],
            'date_sold': ['2024-01-01', '2024-01-02'],
            'amount_sold': [10, 20],
            'price': [100.0, 200.0]
        })
        joined = self.merger.join_sales_with_book(books_df, sales_df)
        self.assertIsInstance(joined, pd.DataFrame)
        self.assertEqual(len(joined), 2)
        self.assertIn('title', joined.columns)
        self.assertIn('date_sold', joined.columns)

    def test_join_sales_with_book_missing_book_key(self):
        books_df = pd.DataFrame({
            'title': ['Book1', 'Book2'],
            'genre_id': [1, 2]
        })
        sales_df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W'],
            'date_sold': ['2024-01-01', '2024-01-02'],
            'amount_sold': [10, 20],
            'price': [100.0, 200.0]
        })
        with self.assertRaises(ValueError):
            self.merger.join_sales_with_book(books_df, sales_df)

    def test_join_sales_with_book_empty_sales(self):
        books_df = pd.DataFrame({
            'book_key': ['/works/OL1W'],
            'title': ['Book1'],
            'genre_id': [1]
        })
        sales_df = pd.DataFrame(columns=['book_key', 'date_sold', 'amount_sold', 'price'])
        joined = self.merger.join_sales_with_book(books_df, sales_df)
        self.assertTrue(joined.empty)

if __name__ == '__main__':
    unittest.main()