# module8/etl_project/utils/logging_config.py

import logging
import os
from logging.handlers import RotatingFileHandler

def config_logging(log_file_name="etl_process.log",
                     log_dir="logs",
                     log_level=logging.INFO,
                     max_bytes=10*1024*1024, # 10 MB
                     backup_count=5):
    """
    Cấu hình hệ thống logging cho ứng dụng ETL.
    """
    # Đảm bảo thư mục log tồn tại
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_file_path = os.path.join(log_dir, log_file_name)
    logger = logging.getLogger("etl_logger")
    logger.setLevel(log_level)

    # Đảm bảo logger không có handler cũ để tránh ghi log trùng lặp
    if logger.handlers:
        for handler in logger.handlers:
            logger.removeHandler(handler)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    # Cấu hình Handler cho console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Cấu hình Handler cho file
    file_handler = RotatingFileHandler(
        log_file_path,
        maxBytes=max_bytes,
        backupCount=backup_count
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Tránh gửi log lên logger gốc của Python
    logger.propagate = False

    return logger