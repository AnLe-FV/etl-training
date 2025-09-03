# module8/etl_project/loaders/__init__.py

#from .db_loader import ETLLoader as DbLoader # Giả sử db_loader.py chứa ETLLoader, đổi tên thành DbLoader
from .csv_loader import CsvLoader # Import class CsvLoader từ csv_loader.py
from .db_loader import DbLoader