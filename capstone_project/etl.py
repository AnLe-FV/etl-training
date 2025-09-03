import os
import yaml 
import pandas as pd
import logging

from config_manager import ETLConfig
from utils.logging_config import config_logging
from extractors.subject_api_extractor import SubjectAPIExtractor
from extractors.author_api_extractor import AuthorAPIExtractor
from extractors.sales_csv_extractor import SalesCsvExtractor
from transformers.biz_data_preprocessor import DataPreprocessor
from transformers.etl_transformer import ETLTransformer
from loaders.db_loader import DbLoader

class ETLController:
    def __init__(self, config_path):
        #self.logger = logger
        #self.config = ETLConfig(config_path)
        self.config = ETLConfig(config_path).get_config()
        self.logger = config_logging(
            #log_file_name=self.config.get("logging.log_file_name", "etl_process.log"),  # cách này lỗi
            log_file_name=self.config.get("logging", {}).get("log_file_name", "etl_process.log"),
            log_dir=self.config.get("logging", {}).get("log_dir", "logs"),
            log_level=getattr(logging, self.config.get("logging", {}).get("log_level", "INFO").upper())
        )
        
        # Khởi tạo các extractor cụ thể
        self.author_api_extractor = AuthorAPIExtractor(self.config, self.logger)
        self.subject_api_extractor = SubjectAPIExtractor(self.config, self.logger) # Khởi tạo API Extractor
        self.sales_csv_extractor = SalesCsvExtractor(self.config, self.logger)
        self.elt_transformer = ETLTransformer(self.config, self.logger)
        self.db_loader = DbLoader(self.config,self.logger)

    def run_etl(self):
        # Giả lập quá trình ETL
        print("Chạy quá trình ETL...")
        self.logger.info("Bắt đầu quy trình ETL...")
        api_limit = self.config.get('extractor', {}).get('api_limit_per_subject', 10)  # Giới hạn số lượng sách/thể loại
        # Trích xuất Books và Authors từ Open Library Subjects API (User Story 1.1)
        try:
            #print(f"--- DEBUG---, mock testing subject_api_extractor.extract within ETL COntroller, {self.subject_api_extractor.extract(limit=api_limit)}" )
            books_df, authors_df_init = self.subject_api_extractor.extract(limit=api_limit)
            #self.logger.info(f"Đã trích xuất {len(books_df)} sách và {len(authors_df_init)} tác giả từ Subject API.")
        except Exception as e:
            self.logger.critical(f"Lỗi nghiêm trọng khi trích xuất từ Subject API: {e}. Dừng quy trình ETL.", exc_info=True)
            return 
        #authors_df_init = pd.DataFrame() for supressing while testing
        authors_bio_df  = pd.DataFrame()
        #self.csv_loader.load_to_csv(authors_df_init)
        #self.csv_loader.load_to_csv(books_df)
        # --- Trích xuất Dữ liệu Nhân khẩu học của Tác giả từ Open Library Authors API (User Story 1.2) ---
        if not authors_df_init.empty and 'author_key' in authors_df_init.columns:
            # Lấy Series của các author_key duy nhất
            unique_author_keys = authors_df_init['author_key'].unique()
            # Áp dụng .str.replace() trực tiếp trên Series để bóc tách
            # .str.strip() để xóa khoảng trắng thừa nếu có
            author_keys_series = pd.Series(unique_author_keys).str.replace('/authors/', '', regex=False).str.strip()
            # Lọc bỏ các giá trị rỗng hoặc NaN sau khi làm sạch
            # Convert to list for the API call
            author_keys = author_keys_series[author_keys_series != ''].dropna().tolist()
            self.logger.info(f"Retrieved author_keys : {len(author_keys)}")            
            try:
                #pass # temporary supress for debugging purpose
                # Gọi extractor và gán kết quả vào authors_bio_df
                authors_bio_df = self.author_api_extractor.extract(author_keys)
                self.logger.info(f"Đã trích xuất dữ liệu Author bio from API: {len(authors_bio_df)} bản ghi.")
                #self.csv_loader.load_to_csv(authors_bio_df)    # for debug chek
            except Exception as e:
                self.logger.warning(f"Lỗi khi extract Author info from API: {e}. ", exc_info=True)
                pass
        else:
            self.logger.warning("Không có dữ liệu Author từ Subject API hoặc cột 'author_key' bị thiếu, bỏ qua trích xuất nhân khẩu học tác giả. " \
            " Just go on")        
            pass 

        #self.logger.info(f"extracted Author bio: {authors_bio_df.head()} ...")

        try:
            #pass # temporary supress for debugging purpose
            sales_df = self.sales_csv_extractor.extract()
            #print(f"DEBUG , extracted sales data : {sales_df.head()}")
        except Exception as e:
            self.logger.critical(f"Lỗi nghiêm trọng khi extract từ Sales csv: {e}. Dừng quy trình ETL.", exc_info=True)
            return 

        try:
            final_data_for_db = self.elt_transformer.transform(books_df,
                                authors_df_init,
                                authors_bio_df,
                                sales_df)
            #self.csv_loader.put_to_csv_file(final_author_df,'final_author.csv')    
            
        except Exception as e:
            self.logger.critical(f"Lỗi nghiêm trọng khi transform data: {e}. Dừng quy trình ETL.", exc_info=True)
            return 

         # --- LOAD ---
        self.logger.info("...Loading data...")
        # Load to SQLite Database (User Story 3.2)
        try:
            self.db_loader.load(final_data_for_db) # Truyền dictionary DataFrames
        except Exception as e:
            self.logger.critical(f"Lỗi nghiêm trọng khi load dữ liệu vào Database: {e}. Dừng quy trình ETL.", exc_info=True)
            return 

        self.logger.info("---- Quy trình ETL hoàn tất thành công!----")
        return        

# simplest main block to run the ETL process
if __name__ == "__main__":
    import time
    import tempfile
    import logging

    # --- Tạo thư mục và đường dẫn cố định ---
    base_data_dir = os.path.join(os.getcwd(), 'module8','capstone_project')
    #base_data_dir = os.getcwd()
    config_dir = os.path.join(base_data_dir, 'config')
    data_input_dir = os.path.join(base_data_dir, 'input')
    data_output_dir = os.path.join(base_data_dir, 'output')
    log_dir = os.path.join(base_data_dir, 'logs')

    os.makedirs(config_dir, exist_ok=True)
    os.makedirs(data_input_dir, exist_ok=True)
    os.makedirs(data_output_dir, exist_ok=True)
    os.makedirs(log_dir, exist_ok=True)

    print(f"Dữ liệu ETL sẽ được lưu trữ tại: {base_data_dir}")

    # ĐỔI TÊN FILE CẤU HÌNH SANG .yaml
    config_file_path = os.path.join(config_dir, 'etl_config.yaml')

    # Cấu hình mẫu (sử dụng cấu trúc dictionary)
    sample_config = {
        "logging": {
            "log_file_name": "etl_process.log",
            "log_dir": log_dir,
            "log_level": "DEBUG"
        },
        "extractor": {
            #"customer_file_path": os.path.join(data_input_dir, 'customers.csv'),
            "sales_file_path": os.path.join(data_input_dir, 'sales_data.csv'),
            "extract_db_path": os.path.join(data_input_dir, 'products.db'),
            #"sql_query": "SELECT * FROM products",
            "openlibrary_subjects_api_url": "https://openlibrary.org/subjects/",
            "openlibrary_authors_api_url":"https://openlibrary.org/authors/",
            "api_timeout_seconds": 15,
            "subject_categories": [
                "architecture",
                "art_instruction",
                "art_history",
                "dance",
                "design",
                "fashion",
                "film",
                "graphic_design",
                "music",
                "music_theory",
                "painting",
                "photography"
            ],
            "api_limit_per_subject": 2
        },
        "loader": {
            "output_csv_path": os.path.join(data_output_dir, 'output_check.csv'),
            "load_db_path": os.path.join(data_output_dir, 'book_sales.db'),
            "output_dir": data_output_dir
            #"sales_table_name": "sales_data"
        },
        "pipeline_control": {
            #"continue_on_missing_customer_file": True,
            #"continue_on_missing_order_file": False, 
            #"continue_on_missing_product_db": True,
            "api_retries": 5, 
            "api_retry_delay_seconds": 5,
            "retry_attempts_load_data": 3,
            "delay_load_data": 1
        }
    }
    
    #Sử dụng yaml.dump để ghi vào file YAML ---
#if not os.path.exists(config_file_path):
    with open(config_file_path, 'w', encoding='utf-8') as f:
        yaml.dump(sample_config, f, default_flow_style=False, sort_keys=False)
        #print(f"Đã tạo file cấu hình YAML thành công tại: {config_file_path}")

    # with open(config_file_path, 'r', encoding='utf-8') as file:
    #     for line in file:
    #         print(line, end='')  # end='' để tránh in thêm xuống dòng

    # Thiết lập logger
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    # Tạo đối tượng ETLController
    etl_controller = ETLController(config_path=config_file_path)

    start_time = time.time()

    try:
        etl_controller.run_etl()
    except Exception as e:
        print(f"Lỗi trong quá trình chạy ETL: {e}")
        etl_controller.logger.critical(f"Lỗi trong quá trình chạy ETL: {e}", exc_info=True)
    end_time = time.time()
    print(f"Thời gian chạy: {end_time - start_time:.2f} seconds")
    