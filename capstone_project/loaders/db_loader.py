# module8/etl_project/loaders/db_loader.py

import pandas as pd
import sqlite3
import os
import time
import logging # Đảm bảo import logging nếu dùng cấp độ log

from .base_loader import BaseLoader # Import BaseLoader

class DbLoader(BaseLoader):
    """
    Chịu trách nhiệm load dữ liệu đã làm sạch và chuyển đổi vào cơ sở dữ liệu SQLite.
    Triển khai tính năng tạo schema và cơ chế retry cho các thao tác tải.
    """
    def __init__(self, config, logger):
        super().__init__(config, logger) # Gọi constructor của lớp cha
        
        # Lấy các đường dẫn và tên bảng từ cấu hình
        self.db_path = self.config.get('loader',{}).get('load_db_path')
        # self.db_path = self.config.get_config().get('loader').get('load_db_path') # Nếu config là dictionary thuần túy
        self.max_retries = self.config.get('pipeline_control',{}).get('retry_attempts_load_data', 3)
        self.retry_delay = self.config.get('pipeline_control',{}).get('delay_load_data', 5)

        # Định nghĩa lược đồ DB dưới dạng dictionary (để dễ quản lý)
        # Các key là tên bảng, value là câu lệnh CREATE TABLE IF NOT EXISTS
        self.db_schema = {
            "Genres": """
                CREATE TABLE IF NOT EXISTS Genres (
                    genre_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    genre_name TEXT NOT NULL UNIQUE,
                    total_genre_revenue REAL
                );
            """,
            "Authors": """
                CREATE TABLE IF NOT EXISTS Authors (
                    author_key TEXT PRIMARY KEY NOT NULL,
                    author_name TEXT,
                    personal_name TEXT,
                    birth_date TEXT,
                    death_date TEXT,
                    bio TEXT,
                    wikipedia_url TEXT,
                    fuller_name TEXT,
                    works_count INTEGER
                );
            """,
            "Books": """
                CREATE TABLE IF NOT EXISTS Books (
                    book_key TEXT PRIMARY KEY NOT NULL,
                    title TEXT NOT NULL,
                    edition_count INTEGER,
                    first_publish_year INTEGER,
                    genre_id INTEGER,
                    FOREIGN KEY (genre_id) REFERENCES Genres (genre_id)
                        ON UPDATE CASCADE
                        ON DELETE SET NULL
                );
            """,
            "BookAuthors": """
                CREATE TABLE IF NOT EXISTS BookAuthors (
                    book_key TEXT NOT NULL,
                    author_key TEXT NOT NULL,
                    PRIMARY KEY (book_key, author_key),
                    FOREIGN KEY (book_key) REFERENCES Books (book_key)
                        ON UPDATE CASCADE
                        ON DELETE CASCADE,
                    FOREIGN KEY (author_key) REFERENCES Authors (author_key)
                        ON UPDATE CASCADE
                        ON DELETE CASCADE
                );
            """,
            "Sales": """
                CREATE TABLE IF NOT EXISTS Sales (
                    sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_key TEXT NOT NULL,
                    date_sold TEXT NOT NULL,
                    amount_sold INTEGER NOT NULL,
                    price REAL NOT NULL,
                    -- Các cột bổ sung từ Books (từ phép gộp trong Transform)
                    title TEXT NOT NULL,
                    edition_count INTEGER,
                    first_publish_year INTEGER,
                    genre_id INTEGER,
                    total_revenue REAL, -- Cột dẫn xuất total_revenue
                    FOREIGN KEY (book_key) REFERENCES Books (book_key)
                        ON UPDATE CASCADE
                        ON DELETE RESTRICT,
                    FOREIGN KEY (genre_id) REFERENCES Genres (genre_id)
                        ON UPDATE CASCADE
                        ON DELETE SET NULL
                );
            """
        }

        # Định nghĩa thứ tự tải bảng để đảm bảo ràng buộc FK được thỏa mãn
        self.load_order = ["Genres", "Authors", "Books", "BookAuthors", "Sales"]


    def _create_db_schema(self, db_path: str):
        """
        Tạo cấu trúc bảng trong cơ sở dữ liệu SQLite theo lược đồ đã định nghĩa.
        """
        if not db_path:
            self.logger.critical("Đường dẫn database không được cấu hình để tạo schema.")
            raise ValueError("Đường dẫn database không được cấu hình.")

        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
            self.logger.info(f"Đã tạo thư mục database: {db_dir}")

        self.logger.info(f"Bắt đầu tạo lược đồ DB tại: {db_path}")
        try:
            with sqlite3.connect(db_path) as conn:
                cursor = conn.cursor()
                for table_name in self.load_order: # Dùng thứ tự tải để tạo bảng
                    sql_create_table = self.db_schema.get(table_name)
                    if sql_create_table:
                        cursor.execute(sql_create_table)
                        self.logger.debug(f"Đã tạo/kiểm tra bảng '{table_name}' trong DB.")
                    else:
                        self.logger.warning(f"Không tìm thấy DDL cho bảng '{table_name}' trong db_schema.")
                conn.commit()
            self.logger.info("DB schema đã được tạo/kiểm tra thành công.")
        except Exception as e:
            self.logger.critical(f"Lỗi khi DB schema tại {db_path}: {e}", exc_info=True)
            raise

    def _load_data_to_table(self, df: pd.DataFrame, db_path: str, table_name: str):
        """
        Thực hiện thao tác tải dữ liệu một lần duy nhất vào một bảng SQLite cụ thể.
        Không chứa logic retry.
        Sẽ raise Exception nếu thất bại.
        """
        if df.empty:
            self.logger.warning(f"DataFrame cho bảng '{table_name}' rỗng. Bỏ qua tải dữ liệu.")
            return

        self.logger.info(f"    - Đang load {len(df)} bản ghi vào bảng '{table_name}' trong DB: {db_path}...")
        
        # Mặc dù đã create_db_schema, nhưng gọi lại os.makedirs in defensive style
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)

        try:
            with sqlite3.connect(db_path) as conn:
                # Sử dụng if_exists='append' để thêm dữ liệu mới
                # hoặc 'replace' nếu muốn xóa và tạo lại bảng mỗi lần chạy (idempotent đơn giản)
                # 'replace' sẽ loại bỏ các ràng buộc FK, vì vậy CREATE TABLE phải chạy trước
                # Với lược đồ FK đã định nghĩa, 'append' hoặc 'upsert' phức tạp hơn sẽ tốt hơn.
                # Tuy nhiên, đề bài nói 'if_exists=replace' cho phép chạy nhiều lần.
                # => Có thể cần TRUNCATE (hoặc DELETE ALL) trước khi INSERT, hoặc dùng 'replace'
                # Nếu dùng 'replace', ràng buộc FK sẽ không được kiểm tra trong SQLite cho đến khi giao dịch kết thúc.
                # Nếu muốn kiểm tra FK, cần dùng if_exists='append' và quản lý transaction/upsert thủ công.
                
                # Với yêu cầu "idempotent (chạy nhiều lần nhưng không tạo ra dữ liệu trùng lặp)"
                # và đơn giản cho bài tập, 'replace' là cách dễ nhất cho mỗi bảng.
                # Tuy nhiên, nếu dùng 'replace', các ràng buộc FK sẽ không được kiểm tra (vì bảng bị xóa).
                # Để giữ ràng buộc FK, cần TRUNCATE hoặc DELETE ALL trước khi insert.
                
                # Vì _create_db_schema đã chạy, bảng đã có.
                # Nếu muốn idempotent và giữ FK: TRUNCATE/DELETE ALL rồi INSERT
                cursor = conn.cursor()
                cursor.execute(f"DELETE FROM {table_name};") # TRUNCATE/DELETE ALL để idempotent
                df.to_sql(table_name, conn, if_exists='append', index=False) # Sau khi DELETE, append là an toàn

            self.logger.info(f"    - Đã load {len(df)} bản ghi thành công vào bảng '{table_name}' trong DB '{db_path}'.")
        except Exception as e:
            self.logger.error(f"Lỗi khi load dữ liệu vào bảng '{table_name}' trong DB '{db_path}': {e}", exc_info=True)
            raise # Re-raise lỗi

    def load(self, final_data_dict: dict):
        """
        Tải tất cả các DataFrame đã được chuyển đổi vào các bảng tương ứng trong cơ sở dữ liệu SQLite.
        Thực hiện tạo schema và logic retry cho từng bảng.

        Args:
            final_data_dict (dict): Dictionary chứa các DataFrame đã làm sạch và chuẩn hóa,
                                    với key là tên bảng (string) và value là DataFrame.
                                    Ví dụ: {"genres": genres_df, "authors": authors_df_cleaned, ...}
        """
        self.logger.info("Bắt đầu quy trình tải dữ liệu vào Database...")

        if not self.db_path:
            self.logger.critical("Đường dẫn database (loader.load_db_path) không được cấu hình. Bỏ qua tải DB.")
            raise ValueError("Đường dẫn database không được cấu hình.")

        # 1. Tạo lược đồ DB trước khi tải bất kỳ dữ liệu nào
        try:
            self._create_db_schema(self.db_path)
        except Exception as e:
            self.logger.critical(f"Không thể tạo DB schema. Dừng quá trình load to DB: {e}", exc_info=True)
            raise

        # 2. Tải dữ liệu vào từng bảng theo thứ tự phụ thuộc của FK
        # Mỗi lần tải một bảng, sẽ có retry logic
        
        # Mapping tên key trong dict với tên bảng trong DB (có thể trùng)
        # và thứ tự tải đã được định nghĩa trong self.load_order
        
        for table_name in self.load_order:
            df_to_load = final_data_dict.get(table_name) # Lấy DataFrame theo tên bảng (key dict có thể là lowercase)
            
            if df_to_load is None:
                self.logger.warning(f"Không tìm thấy DataFrame cho bảng '{table_name}' trong final_data_dict. Bỏ qua bảng này.")
                continue
            if df_to_load.empty:
                self.logger.warning(f"DataFrame cho bảng '{table_name}' rỗng. Không có dữ liệu để tải. Bỏ qua.")
                continue

            retry_count = 0
            last_error = None
            
            while retry_count < self.max_retries:
                try:
                    self._load_data_to_table(df_to_load, self.db_path, table_name)
                    break # Thành công, thoát vòng lặp retry
                except Exception as e:
                    last_error = e
                    retry_count += 1
                    if retry_count < self.max_retries:
                        self.logger.warning(f"Lỗi khi load bảng '{table_name}' (Lần {retry_count}/{self.max_retries}): {e}. Đang thử lại sau {self.retry_delay} giây...", exc_info=True)
                        time.sleep(self.retry_delay)
                    else:
                        self.logger.critical(f"Load bảng '{table_name}' thất bại sau {self.max_retries} lần thử: {e}", exc_info=True)
                        raise last_error # Raise lỗi cuối cùng

        self.logger.info("Quy trình load dữ liệu vào Database hoàn tất.")