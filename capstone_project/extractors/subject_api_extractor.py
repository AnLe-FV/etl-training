import json
import requests
import pandas as pd
import logging
import time # Để sử dụng time.sleep cho retry
from requests.exceptions import RequestException, HTTPError, ConnectionError, Timeout
from .base_extractor import BaseExtractor

class SubjectAPIExtractor (BaseExtractor):
    """
    Chịu trách nhiệm trích xuất dữ liệu sách và tác giả từ Open Library Subjects API.
    """
    def __init__(self, config, logger):
        #self.config = config
        #self.logger = logger
        super().__init__(config, logger) # Gọi constructor của lớp cha
        # Lấy base URL từ cấu hình
        self.base_url = self.config.get('extractor',{}).get('openlibrary_subjects_api_url', 'https://openlibrary.org/subjects/')
        #self.api_timeout = self.config.get('extractor.api_timeout_seconds', 10) # Timeout cho request
        self.api_timeout = self.config.get('extractor',{}).get('api_timeout_seconds', 10) # Timeout cho request
        #self.max_retries = self.config.get('pipeline_control.api_retries', 3) # Số lần thử lại API
        self.max_retries = self.config.get('pipeline_control',{}).get('api_retries', 3)
        #self.retry_delay = self.config.get('pipeline_control.api_retry_delay_seconds', 2) # Độ trễ giữa các lần thử
        self.retry_delay = self.config.get('pipeline_control',{}).get('api_retry_delay_seconds', 2)

    def _parse_works_data(self, json_data):
        """
        Phân tích dữ liệu JSON trả về từ Subjects API và trích xuất thông tin book và author.
        Trả về 2 danh sách dict: một cho sách, một cho tác giả.
        """
        books = []
        authors = []
        
        works = json_data.get('works', [])
        
        for work in works:
            book_key = work.get('key')
            title = work.get('title')
            edition_count = work.get('edition_count')
            first_publish_year = work.get('first_publish_year')
            
            # Thông tin sách
            books.append({
                'book_key': book_key,
                'title': title,
                'edition_count': edition_count,
                'first_publish_year': first_publish_year,
                'subject_name': json_data.get('name') # Thêm thể loại sách từ phản hồi
            })
            
            # Thông tin tác giả
            if 'authors' in work and isinstance(work['authors'], list):
                for author_info in work['authors']:
                    # Mở rộng để lấy author key từ author_info
                    author_key = author_info.get('key')
                    author_name = author_info.get('name')
                    authors.append({
                        'author_key': author_key,
                        'author_name': author_name,
                        'book_key': book_key # Liên kết tác giả với sách
                    })
        
        return books, authors

    def _extract_single_subject(self, subject_name, limit=None):
        """
        Trích xuất dữ liệu sách và tác giả cho một thể loại cụ thể.
        
        Args:
            subject_name (str): Tên thể loại (ví dụ: 'science_fiction').
            limit (int, optional): Giới hạn số lượng sách trả về. Mặc định là None (không giới hạn).
        
        Returns:
            tuple: (books_df, authors_df) - Hai Pandas DataFrame chứa dữ liệu sách và tác giả.
        """
        #self.logger.info(f"    - Đang trích xuất sách cho thể loại: '{subject_name}'")
        #build URL with subject and limit
        url = f"{self.base_url}{subject_name}.json"
        if limit is not None:
            url += f"?limit={limit}"
        
        try:
            json_data = self._make_api_request(url)
            books_raw, authors_raw = self._parse_works_data(json_data)
            
            books_df = pd.DataFrame(books_raw)
            authors_df = pd.DataFrame(authors_raw)
            
            self.logger.info(f"    - Đã trích xuất {len(books_df)} sách và {len(authors_df)} tác giả cho '{subject_name}'.")
            
            return books_df, authors_df
            
        except Exception as e:
            self.logger.critical(f"Lỗi khi trích xuất dữ liệu cho thể loại '{subject_name}': {e}", exc_info=True)
            # Raise lỗi để ETLController xử lý chiến lược (tiếp tục với rỗng hay dừng)
            raise

    def _extract_all_subjects(self, limit = None):
        self.logger.info(f"    - Đang trích xuất books cho các subject được chỉ định") 
        # Lấy danh sách thể loại từ cấu hình
        subject_categories = self.config.get('extractor', {}).get('subject_categories', [])
        #print(f"something went rong ... {subject_categories}")
        self.logger.info(f"danh sách subjects from config data... {subject_categories}")
        api_limit = self.config.get('extractor', {}).get('api_limit_per_subject', 10)  # Giới hạn số lượng sách/thể loại
        # --- Trích xuất books và author từ Open Library API (User Story 1.1) ---
        all_books_from_api = []
        all_authors_from_api = []
        # --- Khởi tạo api_books và api_authors ---
        api_books = pd.DataFrame()
        api_authors = pd.DataFrame()
        if not subject_categories:
            self.logger.warning("Không có thể loại nào được cấu hình để trích xuất từ Open Library API. Bỏ qua bước này.")
        else:
            for subject in subject_categories:
                try:
                    books_df, authors_df = self._extract_single_subject(subject, limit=api_limit) 
                    all_books_from_api.append(books_df)
                    all_authors_from_api.append(authors_df)
                except Exception as e:
                    self.logger.error(f"Lỗi khi trích xuất thể loại '{subject}' từ API: {e}. Sẽ bỏ qua thể loại này.", exc_info=True)
                    continue
        
        if all_books_from_api:
            api_books = pd.concat(all_books_from_api, ignore_index=True)
            # Loại bỏ các bản ghi trùng lặp nếu một cuốn sách xuất hiện trong nhiều thể loại
            api_books.drop_duplicates(subset=['book_key'], inplace=True) 
            self.logger.info(f"Tổng số sách duy nhất từ API: {len(api_books)}")
        else:
            self.logger.warning("Không có sách nào được trích xuất thành công từ Open Library API.")
        
        if all_authors_from_api:
            api_authors = pd.concat(all_authors_from_api, ignore_index=True)
            # Loại bỏ các bản ghi trùng lặp cho tác giả
            api_authors.drop_duplicates(subset=['author_key'], inplace=True)
            self.logger.info(f"Tổng số tác giả duy nhất từ API: {len(api_authors)}")
        else:
            self.logger.warning("Không có tác giả nào được trích xuất thành công từ Open Library API.")
        
        return api_books, api_authors
    
    def extract(self,limit):
        return self._extract_all_subjects(limit)