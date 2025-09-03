import logging
import unittest
import pandas as pd
import sys
import os
from unittest.mock import Mock, patch

# Thêm thư mục gốc của dự án vào PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Import các module cần thiết từ dự án
from capstone_project.transformers.etl_transformer import ETLTransformer
from capstone_project.config_manager import ETLConfig
from capstone_project.utils.logging_config import config_logging

class TestETLTransformer(unittest.TestCase):

    def setUp(self):
        """Set up test environment trước mỗi test case."""
        # Tạo mock config và logger
        self.mock_config = Mock(spec=ETLConfig)
        self.mock_config.get.side_effect = lambda key, default=None: {
            "logging.log_file_name": "test.log",
            "logging.log_dir": "logs",
            "logging.log_level": "DEBUG"
        }.get(key, default)
        
        self.mock_logger = Mock(spec=logging.Logger)

        # Khởi tạo ETLTransformer với các mock phụ thuộc
        # Chúng ta sẽ mock các class DataPreprocessor, BookSalesMerger, v.v. để kiểm soát hành vi của chúng
        self.transformer = ETLTransformer(self.mock_config, self.mock_logger)

    @patch('capstone_project.transformers.etl_transformer.DataEnricher')
    @patch('capstone_project.transformers.etl_transformer.ETLSupplementor')
    @patch('capstone_project.transformers.etl_transformer.BookSalesMerger')
    @patch('capstone_project.transformers.etl_transformer.DataPreprocessor')
    def test_transform_success(self, MockDataPreprocessor, MockBookSalesMerger, MockETLSupplementor, MockDataEnricher):
        # Khởi tạo transformer sau khi patch (nếu không patch không có tác dụng gì)
        transformer = ETLTransformer(self.mock_config, self.mock_logger)
        """Test thành công luồng transform từ đầu đến cuối."""
        
        # 1. Thiết lập mock cho dữ liệu đầu vào
        #mock_books_df = pd.DataFrame({'book_key': ['OL1W', 'OL2W'], 'title': ['Book A', 'Book B'], 'subject_name': ['SciFi', 'Fantasy']})
        mock_books_df = pd.DataFrame({
            'book_key': ['/works/OL1W', '/works/OL2W'], 
            'title': ['Book A', 'Book B'], 
            'subject_name': ['SciFi', 'Fantasy'],
            'edition_count': [10, 20],  # THÊM CỘT NÀY
            'first_publish_year': [2000, 2010] # THÊM CỘT NÀY
        })
        mock_authors_df_init = pd.DataFrame({'author_key': ['Auth1', 'Auth2'],
                                             'author_name':['Author A','Author B'],
                                              'book_key': ['OL1W', 'OL2W']})
        #mock_authors_bio_df = pd.DataFrame({'author_key': ['Auth1', 'Auth2'], 'birth_date': ['1990', '1980']})
        mock_authors_bio_df = pd.DataFrame({
            'author_key': ['Auth1', 'Auth2'], 
            'birth_date': ['1990', '1980'],
            'author_name': ['Author A', 'Author B'] # <-- THÊM CỘT NÀY
        })
        mock_sales_df = pd.DataFrame({'book_key': ['OL1W', 'OL2W'], 'amount_sold': [10, 20],
                                      'date_sold': ['2023-01-01','2023-02-03'],
                                    'price': [100.0, 38.3]})

        # 2. Thiết lập hành vi trả về của các mock
        # Mock DataPreprocessor._clean_and_validate_books
        mock_books_df_cleaned = mock_books_df.copy().assign(book_key=['OL1W', 'OL2W'])
        mock_books_df_cleaned['genre_id'] = [1, 2]
        mock_books_df_cleaned.drop(columns=['subject_name'], inplace=True)
        MockDataPreprocessor.return_value._clean_and_validate_books.return_value = (mock_books_df_cleaned, {})
        
        # Mock DataPreprocessor._create_genres_df
        mock_genres_df = pd.DataFrame({'genre_id': [1, 2], 'genre_name': ['SciFi', 'Fantasy']})
        mock_genre_id_map = {'SciFi': 1, 'Fantasy': 2}
        MockDataPreprocessor.return_value._create_genres_df.return_value = (mock_genres_df, mock_genre_id_map)

        # Mock DataPreprocessor._enrich_books_with_genres
        MockDataPreprocessor.return_value._enrich_books_with_genres.return_value = mock_books_df_cleaned

        # Mock DataPreprocessor._clean_and_validate_authors
        mock_authors_df_cleaned = pd.DataFrame({'author_key': ['Auth1', 'Auth2'],
                                               'birth_date': ['1990', '1980'],
                                            'author_name': ['An A', 'Bình B']})
        MockDataPreprocessor.return_value._clean_and_validate_authors.return_value = (mock_authors_df_cleaned, {})
        
        # Mock DataPreprocessor._create_book_authors_df
        mock_book_authors_df = pd.DataFrame({'book_key': ['OL1W', 'OL2W'], 'author_key': ['Auth1', 'Auth2']})
        MockDataPreprocessor.return_value._create_book_authors_df.return_value = mock_book_authors_df
        
        # Mock DataPreprocessor._clean_and_validate_sales
        mock_cleaned_sales = mock_sales_df.copy()
        MockDataPreprocessor.return_value._clean_and_validate_sales.return_value = (mock_cleaned_sales, {})
        
        MockDataPreprocessor.return_value._add_genreId_to_books.return_value = mock_books_df_cleaned
        # Mock BookSalesMerger.join_sales_with_book
        mock_merged_sales_books_df = pd.DataFrame({'book_key': ['OL1W', 'OL2W'], 'amount_sold': [10, 20], 'title': ['Book A', 'Book B']})
        MockBookSalesMerger.return_value.join_sales_with_book.return_value = mock_merged_sales_books_df

        # Mock ETLSupplementor.add_total_revenue
        mock_final_sales_books_df = mock_merged_sales_books_df.copy().assign(total_revenue=[1000, 2000])
        MockETLSupplementor.return_value.add_total_revenue.return_value = mock_final_sales_books_df

        # Mock DataEnricher.cal_works_count_by_author
        mock_author_book_counts = pd.DataFrame({'author_key': ['Auth1', 'Auth2'], 'works_count': [1, 1]})
        MockDataEnricher.return_value.cal_works_count_by_author.return_value = mock_author_book_counts

        # Mock DataEnricher.add_works_count_to_author
        mock_final_author_df = mock_authors_df_cleaned.copy().assign(works_count=[1, 1])
        MockDataEnricher.return_value.add_works_count_to_author.return_value = mock_final_author_df
        
        # Mock DataEnricher.calculate_revenue_by_genre
        mock_genre_revenue_df = pd.DataFrame({'genre_id': [1, 2], 'genre_revenue': [1000, 2000]})
        MockDataEnricher.return_value.calculate_revenue_by_genre.return_value = mock_genre_revenue_df

        # Mock DataEnricher.add_genre_revenue
        mock_final_genre_df = mock_genres_df.copy().assign(genre_revenue=[1000, 2000])
        MockDataEnricher.return_value.add_genre_revenue.return_value = mock_final_genre_df
        # 3. Chạy hàm transform
        result = transformer.transform(mock_books_df, mock_authors_df_init, mock_authors_bio_df, mock_sales_df)
        print(f"----- DEBUG --- before assert books_df: {mock_books_df} ")
        # 4. Kiểm tra các khẳng định (Assertions)
        self.assertIsInstance(result, dict)
        self.assertListEqual(sorted(list(result.keys())), sorted(["Books", "Authors", "Genres", "BookAuthors", "Sales"]))
        self.assertFalse(result["Books"].empty)
        self.assertFalse(result["Authors"].empty)
        self.assertFalse(result["Genres"].empty)
        self.assertFalse(result["BookAuthors"].empty)
        self.assertFalse(result["Sales"].empty)

        # Kiểm tra một số phương thức đã được gọi
        MockDataPreprocessor.return_value._clean_and_validate_books.assert_called_once()
        MockBookSalesMerger.return_value.join_sales_with_book.assert_called_once()
        MockETLSupplementor.return_value.add_total_revenue.assert_called_once()

    @patch('capstone_project.transformers.etl_transformer.DataPreprocessor')
    def test_transform_books_validation_failure_abort(self, MockDataPreprocessor):
        """Test luồng transform khi bước clean books fail."""
        
        mock_books_df = pd.DataFrame({'book_key': ['OL1W'], 'title': ['Book A']}) # Thiếu subject_name
        mock_authors_df_init = pd.DataFrame({'author_key': ['Auth1'], 'book_key': ['OL1W']})
        mock_authors_bio_df = pd.DataFrame({'author_key': ['Auth1'], 'birth_date': ['1990']})
        mock_sales_df = pd.DataFrame({'book_key': ['OL1W'], 'amount_sold': [10]})

        # Thiết lập mock để raise ValueError
        MockDataPreprocessor.return_value._clean_and_validate_books.side_effect = ValueError("Test: Missing subject_name column.")
        
        # Kiểm tra exception được raise
        with self.assertRaises(ValueError):
            self.transformer.transform(mock_books_df, mock_authors_df_init, mock_authors_bio_df, mock_sales_df)

        # Kiểm tra các phương thức khác không được gọi
        MockDataPreprocessor.return_value._clean_and_validate_authors.assert_not_called()
        MockDataPreprocessor.return_value._create_genres_df.assert_not_called()
        
    @patch('capstone_project.transformers.etl_transformer.DataPreprocessor')
    def test_transform_authors_validation_failure_continue(self, MockDataPreprocessor):
        """Test luồng transform khi bước clean authors fail nhưng pipeline vẫn tiếp tục."""
        # Khởi tạo transformer sau khi patch
        transformer = ETLTransformer(self.mock_config, self.mock_logger)
        #mock_books_df = pd.DataFrame({'book_key': ['OL1W'], 'title': ['Book A'], 'subject_name': ['SciFi']})
        mock_books_df = pd.DataFrame({
            'book_key': ['OL1W'], 
            'title': ['Book A'], 
            'subject_name': ['SciFi'],
            'edition_count': [10],  # THÊM CỘT NÀY
            'first_publish_year': [2000] # THÊM CỘT NÀY
        })
        mock_authors_df_init = pd.DataFrame() # Giả lập data authors rỗng
        mock_authors_bio_df = pd.DataFrame()
        mock_sales_df = pd.DataFrame({'book_key': ['OL1W'], 'amount_sold': [10],
                                      'date_sold': ['2023-01-01'],
                                    'price': [100.0]})

        # Mock DataPreprocessor._clean_and_validate_books
        mock_books_df_cleaned = mock_books_df.copy().assign(book_key=['OL1W'], genre_id=[1])
        mock_books_df_cleaned.drop(columns=['subject_name'], inplace=True)
        MockDataPreprocessor.return_value._clean_and_validate_books.return_value = (mock_books_df_cleaned, {})
        
        # Mock DataPreprocessor._clean_and_validate_authors
        mock_authors_validation_report = {'schema_validation': {'is_valid': False, 'report': {'missing_columns': ['author_name']}}}
        MockDataPreprocessor.return_value._clean_and_validate_authors.return_value = (pd.DataFrame(), mock_authors_validation_report)

        # Mock DataPreprocessor._clean_and_validate_sales
        mock_cleaned_sales = mock_sales_df.copy()
        MockDataPreprocessor.return_value._clean_and_validate_sales.return_value = (mock_cleaned_sales, {})
        
        # Các bước khác giả lập thành công
        MockDataPreprocessor.return_value._create_genres_df.return_value = (pd.DataFrame({'genre_id': [1], 'genre_name': ['SciFi']}), {'SciFi': 1})
        MockDataPreprocessor.return_value._enrich_books_with_genres.return_value = mock_books_df_cleaned
        MockDataPreprocessor.return_value._create_book_authors_df.return_value = pd.DataFrame(columns=['book_key', 'author_key'])

        # Chạy hàm transform
        result = transformer.transform(mock_books_df, mock_authors_df_init, mock_authors_bio_df, mock_sales_df)
        
        # Kiểm tra kết quả
        self.assertIsInstance(result, dict)
        self.assertListEqual(sorted(list(result.keys())), sorted(["Books", "Authors", "Genres", "BookAuthors", "Sales"]))

        # Kiểm tra DataFrame "Authors" rỗng
        self.assertTrue(result["Authors"].empty)
        # Kiểm tra các bước sau đó vẫn được gọi
        MockDataPreprocessor.return_value._clean_and_validate_sales.assert_called_once()


if __name__ == '__main__':
    unittest.main()