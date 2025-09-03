

from .base_extractor import BaseExtractor

class SalesCsvExtractor(BaseExtractor) : 
    """Chịu trách nhiệm trích xuất dữ liệu từ các nguồn."""
    def __init__(self, config, logger):
        super().__init__(config, logger) # Rất quan trọng!
        self.file_path = self.config.get('extractor',{}).get('sales_file_path') #

    def extract(self):
        self.logger.info("    - Đang trích xuất dữ liệu khách hàng...")
        print(f"DEBUG path to sales file: {self.file_path}")
        csv_data = self._read_csv_data(self.file_path, "Sales")
        return csv_data