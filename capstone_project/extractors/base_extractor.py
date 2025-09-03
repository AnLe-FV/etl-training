# module8/etl_project/extractors/base_extractor.py
import os
import time
import requests
import pandas as pd
import json
from requests.exceptions import RequestException, HTTPError, ConnectionError, Timeout

import logging # Cần để BaseExtractor có thể nhận và sử dụng logger
import pandas as pd # Cần nếu các phương thức dùng DataFrame hoặc type hints

class BaseExtractor:
    """
    Lớp cơ sở trừu tượng cho tất cả các Extractor trong quy trình ETL.
    Đảm bảo các Extractor có cấu trúc khởi tạo và phương thức extract chung.
    """
    def __init__(self, config, logger):
        """
        Khởi tạo BaseExtractor.

        Args:
            config: Đối tượng cấu hình (ví dụ: ETLConfig instance).
            logger: Đối tượng logger để ghi log.
        """
        self.config = config
        self.logger = logger
        self.api_timeout = self.config.get('extractor', {}).get('api_timeout_seconds',10)
        self.max_retries = self.config.get('pipeline_control',{}).get('api_retries', 3)
        self.retry_delay = self.config.get('pipeline_control',{}).get('api_retry_delay_seconds', 2)
        self.logger.debug(f"Đã khởi tạo BaseExtractor cho {self.__class__.__name__}.")

    def _read_csv_data(self, file_path, data_name, chunk_size=10000):
        if not file_path:
            self.logger.critical(f"Đường dẫn file {data_name} không được cấu hình.")
            raise ValueError(f"Đường dẫn file {data_name} không được cấu hình.")
        if not os.path.exists(file_path):
            self.logger.critical(f"File not found for {data_name} at {file_path}")    
            raise FileNotFoundError(f"File không tồn tại: {file_path} for {data_name}" )
        if not file_path.lower().endswith('.csv'):
            self.logger.critical(f"File for {data_name} không có đuôi csv")
            raise FileNotFoundError(f"File for {data_name} không có đuôi csv")
        
        try:
            # Đọc file và log thành công, sử dụng chunksize để xử lý file lớn
            chunks = []
            for chunk in pd.read_csv(file_path, chunksize=chunk_size):
                chunks.append(chunk)
                self.logger.info(f"Đã đọc {len(chunks)} chunks từ file {file_path} for {data_name}")
            df = pd.concat(chunks, ignore_index=True)
            # Xử lý trường hợp file chỉ có header và không có dữ liệu
            if df.empty and pd.read_csv(file_path).columns.size > 0:
                 self.logger.warning(f"File tồn tại nhưng không có dữ liệu (chỉ có header) at: '{file_path}'")
                 return df
            self.logger.info(f"Đọc file thành công: {file_path}. Kết thúc trích xuất CSV for {data_name}")
            return df
        
        # except pd.errors.EmptyDataError:
        #     self.logger.warning("File tồn tại nhưng hoàn toàn rỗng")
        #     return pd.DataFrame()
        except pd.errors.ParserError as e:
            self.logger.warning("Lỗi format dữ liệu của CSV")
            raise e
        except Exception as e:
            self.logger.critical(f"Lỗi không xác định: {str(e)}", exc_info=True)
            raise e
    
    def _make_api_request(self, url: str) -> dict:
        """
        Thực hiện gọi API với cơ chế retry và xử lý lỗi cơ bản.
        Phương thức này có thể được tái sử dụng bởi mọi API Extractor kế thừa.
        """
        # Đây là một ví dụ về cách bạn có thể tái sử dụng _make_api_request
        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                self.logger.debug(f"  Call given API : {url} (attempt {attempt}/{self.max_retries})")
                response = requests.get(url, timeout=self.api_timeout)
                response.raise_for_status()
                self.logger.debug(f" the API responded successfully: {url}")
                return response.json()
            except (ConnectionError, Timeout) as e:
                last_error = e
                self.logger.warning(f"  Connection/ timeout API error for {url} (Lần {attempt}): {e}")
            except HTTPError as e:
                last_error = e
                self.logger.error(f"  Lỗi HTTP từ API cho {url} (Lần {attempt}): {e}. Status code: {response.status_code}")
                if 400 <= response.status_code < 500:
                    self.logger.critical(f"  Lỗi client (4xx) không thể recover. Dừng retry.")
                    raise
            except json.JSONDecodeError as e:
                last_error = e
                self.logger.error(f"  Lỗi parse JSON từ API response cho {url} (Lần {attempt}): {e}")
            except RequestException as e:
                last_error = e
                self.logger.error(f"  Lỗi Request không xác định cho API  {url} (Lần {attempt}): {e}")
            

            if attempt < self.max_retries:
                self.logger.info(f"  Đang thử lại API  sau {self.retry_delay} giây...")
                time.sleep(self.retry_delay)
            else:
                self.logger.critical(f"  Call API thất bại sau {self.max_retries} lần thử cho URL: {url}")
                raise last_error

        raise Exception("Cannot call API.")

    #abstractmethod
    #@abstractmethod
    def extract(self):
        """
        Phương thức trừu tượng bắt buộc các lớp con phải triển khai.
        Chứa logic cụ thể để trích xuất dữ liệu từ nguồn và trả về dưới dạng DataFrame.

        Returns:
            pd.DataFrame: DataFrame chứa dữ liệu đã trích xuất.
        """
        #return pd.DataFrame() #fake value
        pass # Phương thức trừu tượng không có nội dung, chỉ định nghĩa giao diện