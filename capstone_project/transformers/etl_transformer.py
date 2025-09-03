import pandas as pd
import json
import numpy as np

import pandas.api.types as pd_types

from .biz_data_preprocessor import DataPreprocessor
from .books_sales_merger import BookSalesMerger
from .etl_supplementor import ETLSupplementor, DataEnricher

class ETLTransformer:
    """Chịu trách nhiệm chuyển đổi dữ liệu."""
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger

        self.data_preprocessor = DataPreprocessor(self.config, self.logger)
        self.books_sales_merger = BookSalesMerger(self.config, self.logger)
        self.etl_supplementor = ETLSupplementor(self.config, self.logger)
        self.data_enricher = DataEnricher(self.config, self.logger)

    def transform(self,books, author_init, authors_bio,sales):
        self.logger.info("Đang thực hiện các phép biến đổi dữ liệu...")
        genres_df = pd.DataFrame()
        processed_authors = pd.DataFrame()
        book_authors_df = pd.DataFrame()
        processed_books = pd.DataFrame()
        cleaned_sales = pd.DataFrame()
        # Khởi tạo báo cáo validation
        all_validation_reports = {}

        try:
            processed_books, books_validation_report = self.data_preprocessor._clean_and_validate_books(books)
            all_validation_reports["books_validation"] = books_validation_report
            self.logger.info(f"Books Validation Report: {json.dumps(books_validation_report)}")
            self.logger.info(f"Cleaned up Books infor. df {processed_books.head()}")
        except Exception as e:
            self.logger.critical(f"Lỗi nghiêm trọng khi làm sạch/xác thực Books DataFrame: {e}. Abort", exc_info=True)
            raise e 

        #Làm sạch và xác thực Authors DataFrame
        try:
            processed_authors, authors_validation_report = self.data_preprocessor._clean_and_validate_authors(author_init, authors_bio)
            all_validation_reports["authors_validation"] = authors_validation_report
            self.logger.info(f"Authors Validation Report: {json.dumps(authors_validation_report)}")
        except Exception as e:
            self.logger.critical(f"Lỗi nghiêm trọng khi làm sạch/xác thực Authors DataFrame: {e}. Abort", exc_info=True)
            raise e

        # Tạo Genres DataFrame và ánh xạ genre_id
        try:
            genres_df, genre_id_map = self.data_preprocessor._create_genres_df(processed_books)
            self.logger.info(f"Đã tạo Genres DataFrame với {len(genres_df)} thể loại: {genres_df.head()}")
        except Exception as e:
            self.logger.critical(f"Lỗi khi tạo Genres DataFrame: {e}. Sẽ tiếp tục với DataFrame rỗng.", exc_info=True)
            genres_df = pd.DataFrame()
            genre_id_map = {}   

        # Cập nhật books_df_cleaned với genre_id
        try:
            processed_books = self.data_preprocessor._add_genreId_to_books(processed_books,genre_id_map)
        except Exception as e:
            self.logger.critical(f"Lỗi khi thêm 'genre_id' vào Books DataFrame: {e}. Sẽ tiếp tục với Books DataFrame hiện có.", exc_info=True)
        # 5. Tạo BookAuthors DataFrame
        try:
            book_authors_df = self.data_preprocessor._create_book_authors_df(author_init) # api_authors_df gốc chứa book_key, author_key
            self.logger.info(f"Đã tạo BookAuthors DataFrame với {len(book_authors_df)} liên kết.")
            #self.logger.info(f"Books Author infor. df {book_authors_df.head()}")
        except Exception as e:
            self.logger.critical(f"Lỗi khi tạo BookAuthors DataFrame: {e}. Sẽ tiếp tục với DataFrame rỗng.", exc_info=True)
            book_authors_df = pd.DataFrame()

        # clean Sales data
        try:
            cleaned_sales, sales_validation_report = self.data_preprocessor._clean_and_validate_sales(sales)
            all_validation_reports["sales_validation"] = sales_validation_report
            self.logger.info(f"Sales Validation Report: {json.dumps(sales_validation_report)}")
        except Exception as e:
            self.logger.critical(f"Lỗi nghiêm trọng khi làm sạch/xác thực Sales DataFrame: {e}. Abort", exc_info=True)
            raise e
        
        try:
            #merged_books_sales_df = self.books_sales_merger.merge_books_with_sales(processed_books, cleaned_sales)
            merged_sales_books_df = self.books_sales_merger.join_sales_with_book(processed_books, cleaned_sales)
            #self.logger.info("Merged Sales-Books DF head: \n" + str(merged_sales_books_df.head()))
        except Exception as e:
            self.logger.warning(f"Lỗi khi gộp dữ liệu Sales và Books: {e}. Dừng ETL.", exc_info=True)
            pass
        
        #try: Final Sales data
        final_sales_books_df = self.etl_supplementor.add_total_revenue(merged_sales_books_df)
        self.logger.info("final sales  DF head: \n" + str(final_sales_books_df.head()))

        genre_revenue_df = pd.DataFrame()
        try:
            genre_revenue_df = self.data_enricher.calculate_revenue_by_genre(final_sales_books_df)
        except Exception as e:
            self.logger.warning(f"Lỗi khi tính toán revenue by Genre: {e}. Continue on without it.", exc_info=True)
            pass
        final_genre_df =  genres_df   
        try:
            final_genre_df = self.data_enricher.add_genre_revenue(genres_df,genre_revenue_df)
            self.logger.info("final Genre  DF head: \n" + str(final_genre_df.head()))
        except Exception as e:
            self.logger.warning(f"Error trying adding revenue to Genre data frame: {e}. Continue on without it.", exc_info=True)
            pass 
        author_book_counts = pd.DataFrame()
        try:
            author_book_counts = self.data_enricher.cal_works_count_by_author(book_authors_df)
        except Exception as e:
            self.logger.warning(f"Lỗi khi tính toán books counts by Author: {e}. Continue on without it.", exc_info=True)
            pass
        final_author_df =  processed_authors   
        try:
            final_author_df = self.data_enricher.add_works_count_to_author(processed_authors,author_book_counts)
        except Exception as e:
            self.logger.warning(f"Error trying to add books counts to Author: {e}. Continue on without it.", exc_info=True)
            pass
        final_books_df = processed_books
        #print(f"----- DEBUG --- within Transformer books_df: {final_books_df} ")
        #return (final_books_df,final_author_df,final_genre_df,book_authors_df,final_sales_books_df)
        return {
            "Books": final_books_df,
            "Authors": final_author_df,
            "Genres": final_genre_df,
            "BookAuthors": book_authors_df,
            "Sales": final_sales_books_df
        }
    