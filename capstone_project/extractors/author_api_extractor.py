import json
import time
import requests
import pandas as pd
from requests.exceptions import RequestException, HTTPError, ConnectionError, Timeout
from .base_extractor import BaseExtractor
# --- Class mới cho User Story 1.2: ---
class AuthorAPIExtractor(BaseExtractor):
    """
    Chịu trách nhiệm tìm nạp dữ liệu Author bio từ Open Library API.
    """
    def __init__(self, config, logger):
        super().__init__(config, logger)
        # Base URL cho Author API (openlibrary.org/authors/{key}.json)
        self.base_url = self.config.get('extractor', {}).get('openlibrary_authors_api_url')
        #self.logger.info(f"DEBUG thực tế dùng get hai lần ('extractor', .get('openlibrary_authors_api_url'  thì ra {self.base_url} ")
        self.api_timeout = self.config.get('extractor', {}).get('api_timeout_seconds',10)
        self.max_retries = self.config.get('pipeline_control',{}).get('api_retries', 3)
        self.retry_delay = self.config.get('pipeline_control',{}).get('api_retry_delay_seconds', 2)

    def _parse_author_data(self, json_data: dict) -> dict:
        """
        Phân tích dữ liệu JSON trả về từ Author API và trích xuất thông tin nhân khẩu học.
        """
        author_info = {}
        if json_data:
            author_info['author_key'] = json_data.get('key')
            author_info['author_name'] = json_data.get('name')
            author_info['personal_name'] = json_data.get('personal_name')
            author_info['birth_date'] = json_data.get('birth_date')
            author_info['death_date'] = json_data.get('death_date')
            # Lấy thông tin bio nếu có, có thể là string hoặc dict
            bio = json_data.get('bio')
            if isinstance(bio, dict) and 'value' in bio:
                author_info['bio'] = bio['value']
            elif isinstance(bio, str):
                author_info['bio'] = bio
            else:
                author_info['bio'] = None
            
            author_info['wikipedia_url'] = json_data.get('wikipedia')
            author_info['fuller_name'] = json_data.get('fuller_name')
            
        return author_info

    def extract(self, author_keys: list[str]) -> pd.DataFrame:
        """
        Tìm nạp dữ liệu nhân khẩu học cho một danh sách các tác giả.
        
        Args:
            author_keys (list[str]): Danh sách các author_key (e.g., '/authors/OL22098A').
            
        Returns:
            pd.DataFrame: DataFrame chứa thông tin nhân khẩu học của các tác giả.
        """
        self.logger.info(f"    - Đang trích xuất dữ liệu nhân khẩu học cho {len(author_keys)} author.")
        
        all_author_bios = []
        
        if not author_keys:
            self.logger.warning("Không có author_key nào được cung cấp để extract Author Bio info. Trả về DataFrame rỗng.")
            return pd.DataFrame()
            
        for author_key in author_keys:
            url = f"{self.base_url}{author_key}.json" #
            try:
                self.logger.debug(f"      - Extract bio info. for author : {author_key} (URL: {url})...")
                json_data = self._make_api_request(url) #call function in BaseExtractor
                author_info = self._parse_author_data(json_data)
                if author_info:
                    all_author_bios.append(author_info)
                self.logger.debug(f"      - Đã trích xuất thông tin cho tác giả: {author_key}")
            except Exception as e:
                self.logger.error(f"      - Lỗi khi trích xuất nhân khẩu học cho tác giả '{author_key}': {e}. Sẽ bỏ qua tác giả này.", exc_info=True)
                # Bỏ qua tác giả lỗi và tiếp tục với các tác giả khác.
                continue
        
        author_bios_df = pd.DataFrame(all_author_bios)
        self.logger.info(f"    - Hoàn tất extract Author bio info. Tổng số Author có dữ liệu: {len(author_bios_df)}")
        
        return author_bios_df