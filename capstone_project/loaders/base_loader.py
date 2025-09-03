# module8/etl_project/loaders/base_loader.py

import logging # Cần để BaseLoader có thể nhận và sử dụng logger
import pandas as pd # Cần nếu các phương thức dùng DataFrame hoặc type hints

class BaseLoader():
    """
    Lớp cơ sở trừu tượng cho tất cả các Loader trong quy trình ETL.
    Định nghĩa các thuộc tính và phương thức chung, và các phương thức trừu tượng.
    """
    def __init__(self, config, logger):
        """
        Khởi tạo BaseLoader.

        Args:
            config: Đối tượng cấu hình (ví dụ: ETLConfig instance).
            logger: Đối tượng logger để ghi log.
        """
        self.config = config # Đối tượng ETLConfig (hoặc dictionary config)
        self.logger = logger
        self.logger.debug(f"Đã khởi tạo BaseLoader cho {self.__class__.__name__}.")

    def load(self, data): # Giữ data là generic type (có thể là DF, dict of DFs)
        """
        Phương thức trừu tượng bắt buộc các lớp con phải triển khai.
        Chứa logic cụ thể để tải dữ liệu vào đích.

        Args:
            data: Dữ liệu cần tải (kiểu dữ liệu cụ thể phụ thuộc vào lớp con).
        """
        pass # Phương thức trừu tượng không có nội dung, chỉ định nghĩa giao diện