import pandas as pd
import re
import numpy as np
import json
import pandas.api.types as pd_types
import datetime # Import datetime để lấy năm hiện tại
#from loaders.csv_loader import CsvLoader

class DataPreprocessor:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger 
        #self.csv_loader = CsvLoader(self.config,self.logger)

    def _validate_schema(self,df, required_columns, column_types):
        """
        Xác thực lược đồ của DataFrame
        
        Args:
            df (pandas.DataFrame): DataFrame cần xác thực
            required_columns (list): Danh sách các cột bắt buộc
            column_types (dict): Từ điển ánh xạ tên cột với kiểu dữ liệu
            
        Returns:
            tuple: (is_valid, validation_errors)
        """
        # TODO: Triển khai xác thực lược đồ
        is_valid = True  # Thay đổi dựa trên kết quả xác thực
        validation_report = {
            "missing_columns": [],
            "mistyped_columns": []
        }  # Thay đổi bằng báo cáo xác thực thực tế
        missing_cols = [col for col in required_columns 
                        if col not in df.columns]
        #if not all(col in df.columns for col in required_columns):
        if missing_cols:
            is_valid = False
            #validation_report = {f"invalid_value_columns {";".join(missing_cols)}" : missing_cols}
            validation_report["missing_columns"] = missing_cols
            self.logger.error(f"Schema validation failed: Missing required columns: {', '.join(missing_cols)}")
            raise ValueError(f"Required columns missing: {', '.join(missing_cols)}") 
        else: 
            self.logger.debug("All required columns are present.") # Dùng self.logger.debug hoặc info
        
        null_cols = [col for col in required_columns 
                    if df[col].isnull().any()]
        #if not all(col in df.columns for col in required_columns):
        if null_cols:
            is_valid = False
            validation_report["null_columns"] = null_cols
            self.logger.error(f"Schema validation failed:  Required columns is null: {', '.join(null_cols)}")
            raise ValueError(f"Required columns is null : {', '.join(null_cols)}") 
        
        misTyped_cols = [col 
                        for col, expected_type in column_types.items() 
                        if col in df.columns and (str(df[col].dtype) != expected_type)
                        ]
        if misTyped_cols:
            is_valid = False
            #validation_report = {f"invalid_value_columns {";".join(misTyped_cols)}" : misTyped_cols}
            validation_report["mistyped_columns"] = misTyped_cols
        else: 
            self.logger.debug("All existing columns have the right data type as per schema.")

        if not is_valid:
            self.logger.warning(f"Schema validation completed with errors. Report: {json.dumps(validation_report)}") # Dùng json.dumps để in dict đẹp hơn
        else:
            self.logger.info("Schema validation passed successfully.") #    
        return (is_valid, validation_report)   
    
    def _validate_range(self,df, column_ranges):
        """
        Xác thực phạm vi giá trị cho các cột
        
        Args:
            df (pandas.DataFrame): DataFrame cần xác thực
            column_ranges (dict): Từ điển ánh xạ tên cột với tuple (min_value, max_value)
            
        Returns:
            tuple: (is_valid, validation_errors)
        """
        # TODO: Triển khai xác thực phạm vi
        is_valid = True  # Thay đổi dựa trên kết quả xác thực
        validation_report = {}  # Thay đổi bằng báo cáo xác thực thực tế
        # Kiểm tra số
        numeric_ranges = {k: v for k, v in column_ranges.items() 
                     if pd.api.types.is_numeric_dtype(df.get(k))}
        date_ranges = {k: v for k, v in column_ranges.items() 
                  if pd.api.types.is_datetime64_any_dtype(df.get(k))}
    
        try:
            wrongNumeric_cols = [
                col for col, (min_val, max_val) in numeric_ranges.items()
                if col in df.columns and not pd.to_numeric(df[col], errors='coerce').between(min_val, max_val).all()
            ]

             # Kiểm tra ngày tháng
            wrong_dates_cols = []
            for col, (min_date, max_date) in date_ranges.items():
                if not pd.to_datetime(df[col]).between(pd.Timestamp(min_date), pd.Timestamp(max_date)).all():
                    wrong_dates_cols.append(col)
            wrongValue_cols = wrongNumeric_cols + wrong_dates_cols
            
            if wrongValue_cols:
                is_valid = False
                validation_report["invalid_value_columns"] = wrongValue_cols
                self.logger.error(f"Value range check failed: Value out of rangecolumns: {', '.join(wrongValue_cols)}")
            else:
                self.logger.debug("All existing columns have value within indicated range")    
        except Exception as e:
            is_valid = False
            validation_report["validation_process_error"] = f"Lỗi không mong muốn khi check value: {e}"

        if not is_valid:
            self.logger.warning(f"Value Range validation completed with errors. Report: {json.dumps(validation_report)}") # Dùng json.dumps để in dict đẹp hơn
        else:
            self.logger.info("Value range validation passed successfully.") #          
        return (is_valid, validation_report)
    
    def _validate_format(self,df, format_patterns):
        """
        Xác thực định dạng cho các cột
        
        Args:
            df (pandas.DataFrame): DataFrame cần xác thực
            format_patterns (dict): Từ điển ánh xạ tên cột với regex pattern
            
        Returns:
            tuple: (is_valid, validation_errors)
        """
        # TODO: Triển khai xác thực định dạng
        is_valid = True  # Thay đổi dựa trên kết quả xác thực
        validation_report = {}  # Thay đổi bằng báo cáo xác thực thực tế
        wrongPattern_cols = [
            col for col, format in format_patterns.items()
            if col in df.columns 
            and pd_types.is_string_dtype(df[col]) 
            and not df[col].str.match(format).all() #any() sẽ là sai vì đang kết hợp với not
        ]
        if wrongPattern_cols:
            is_valid = False
            validation_report["invalid_format_columns"] = wrongPattern_cols
            self.logger.error(f"Format check failed: Wrong format columns: {', '.join(wrongPattern_cols)}")
        #print(f"DEBUG  {validation_report}")    
        return (is_valid, validation_report)
    
    def _validate_unique(self,df, unique_columns):
        """
        Xác thực tính duy nhất cho các cột
        
        Args:
            df (pandas.DataFrame): DataFrame cần xác thực
            unique_columns (list): Danh sách các cột phải có giá trị duy nhất
            
        Returns:
            tuple: (is_valid, validation_errors)
        """
        # TODO: Triển khai xác thực tính duy nhất
        is_valid = True  # Thay đổi dựa trên kết quả xác thực
        validation_report = {}  # Thay đổi bằng báo cáo xác thực thực tế
        invalid_cols = [col for col in unique_columns 
                    if not df[col].is_unique]
        #if not all(col in df.columns for col in required_columns):
        if invalid_cols:
            is_valid = False
            validation_report["not_un ique_key_columns"] = invalid_cols
            self.logger.error(f"Unique check failed: Not unique key columns: {', '.join(invalid_cols)}")

        return (is_valid, validation_report)

    def generate_validation_report(self,validation_results):
        report_lines = ["Validation Report:"]
        
        for category, errors in validation_results.items():
            if not errors:
                continue
   
            report_lines.append(f"\n{category.replace('_', ' ').title()}:")
            
            if isinstance(errors, dict):  # Xử lý nested dict
                for key, value in errors.items():
                    report_lines.append(f"  - {key}: {value}")
            elif isinstance(errors, list):  # Xử lý list
                for error in errors:
                    report_lines.append(f"  - {error}")
        
        return '\n'.join(report_lines)
    
    
    def _parse_various_dates(self, df:pd.DataFrame, date_columns) -> pd.DataFrame:
        """
        Parse historical dates in DataFrame, handling A.D./B.C. and modern date formats.
        Args:
            df (pd.DataFrame): DataFrame with date columns
            date_columns (list): List of columns to parse (e.g., ['birth_date', 'death_date'])
        
        Returns:
            pd.DataFrame: DataFrame with parsed date columns as integers or 'Unknown'
        """
        df = df.copy()  # Avoid modifying the original DataFrame
        bc_ad_regex = r'^(\d+)\s*(B\.?C\.?|A\.?D\.?)?$'

        def parse_date_vectorized(series):
            # Initialize output as 'Unknown'
            result = pd.Series('Unknown', index=series.index)
            
            # Parse modern dates
            modern_mask = series.str.contains(r'\b\w+\b', na=False)  # Contains non-numeric words
            parsed_modern = pd.to_datetime(series[modern_mask], errors='coerce', format='mixed')
            result[modern_mask & parsed_modern.notna()] = parsed_modern[parsed_modern.notna()].dt.strftime('%Y-%m-%d')
            
            # Parse A.D./B.C. dates
            ad_bc_mask = series.str.match(bc_ad_regex, case=False, na=False)
            extracted = series[ad_bc_mask].str.extract(bc_ad_regex, flags=re.IGNORECASE)
            years = pd.to_numeric(extracted[0], errors='coerce').astype(int)
            eras = extracted[1].fillna('')
            result[ad_bc_mask] = years.where(~eras.str.contains(r'B\.?C\.?', case=False, na=False), -years).astype(str)
            
            return result
        
        def parse_date(date_str):
            if pd.isna(date_str) or not isinstance(date_str, str) or date_str.strip() == '':
                return 'Unknown'
            
            # Try parsing A.D./B.C. dates with regex
            match = re.match(bc_ad_regex, date_str.strip(), re.IGNORECASE)
            if match:
                year = int(match.group(1))
                era = match.group(2)
                if year == 0:  # Invalid year
                    return 'Unknown'
                if era and re.search(r'B\.?C\.?', era, re.IGNORECASE):
                    return str(-year)
                return str(year)

            # Try parsing as modern date first
            try:
                parsed = pd.to_datetime(date_str, errors='coerce', format='mixed')
                if pd.notna(parsed):
                    #return parsed.year
                    return parsed.strftime('%Y-%m-%d')
            except (ValueError, TypeError):
                pass 
            # Handle non-date strings like 'still alive mate'
            return 'Unknown'
    
        for date_col in date_columns:
            if date_col in df.columns and not df[date_col].isnull().all():
                # df[date_col] = df[date_col].apply(parse_date) for standard processing 
                df[date_col] = parse_date_vectorized(df[date_col]) #for handling large DataFrame 
                self.logger.info(f"----------Đã chuẩn hóa cột '{date_col}' của Author Bio. ----------")
                #print(df[['author_key', 'author_name', date_col]])
        
        return df
    
    def _clean_and_validate_books(self, books_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
        """
        Làm sạch và xác thực dữ liệu Books (Books DataFrame).

        Args:
            books_df (pd.DataFrame): DataFrame chứa dữ liệu sách thô từ Extractor.

        Returns:
            pd.DataFrame: DataFrame Books đã làm sạch và xác thực.
            Raises ValueError nếu có lỗi schema không thể khắc phục.
        """
        self.logger.info("Bắt đầu làm sạch và xác thực dữ liệu Books (Books DataFrame)...")
        # 1. Kiểm tra DataFrame đầu vào rỗng
        if books_df.empty:
            self.logger.warning("Books DataFrame đầu vào rỗng. Bỏ qua làm sạch và xác thực.")
            return pd.DataFrame(),{}

        # 2. Định nghĩa Schema và Quy tắc Validation cho Books
        # Dựa trên: book_key, title, edition_count, first_publish_year, subject_name
        # và lược đồ DB: book_key TEXT PRIMARY KEY NOT NULL, title TEXT NOT NULL,
        #               edition_count INTEGER, first_publish_year INTEGER, genre_id INTEGER
        
        books_required_cols = ['book_key', 'title', 'subject_name'] # subject_name để tạo genre
        books_column_types = {
            'book_key': 'object', # string
            'title': 'object',    # string
            'edition_count': 'int64', # có thể là float64 nếu có NaN
            'first_publish_year': 'int64', # có thể là float64 nếu có NaN
            'subject_name': 'object' # string
        }
        validation_report = {}
        books_unique_cols = ['book_key']

        # Lấy năm hiện tại để làm giới hạn trên cho first_publish_year
        current_year = datetime.datetime.now().year #

        # Định nghĩa quy tắc range cho first_publish_year
        books_range_rules = {
            'first_publish_year': (0, current_year) # Năm không âm và không vượt quá năm hiện tại
        }

        # Không có xác thực phạm vi cụ thể hay format pattern cho books ngay tại đây.

        # 3. Validate Schema cơ bản (Kiểm tra cột bắt buộc và null)
        # _validate_schema đã tự raise ValueError nếu thiếu cột bắt buộc/null
        is_valid_schema, schema_report = self._validate_schema(
            books_df, books_required_cols, books_column_types
        )
        validation_report["schema_validation"] = {"is_valid": is_valid_schema, "report": schema_report}
        # Nếu _validate_schema không raise, thì schema cơ bản là ổn.

        # 4. Làm sạch book_key (loại bỏ tiền tố '/works/')
        # Đảm bảo cột book_key tồn tại trước khi thao tác
        if 'book_key' in books_df.columns:
            original_book_keys_count = len(books_df)
            books_df['book_key'] = books_df['book_key'].astype(str).str.replace('/works/', '', regex=False).str.strip()
            # Xử lý các book_id rỗng sau khi làm sạch (có thể từ NaN ban đầu hoặc chuỗi chỉ chứa /works/)
            books_df = books_df[books_df['book_key'] != ''].copy() # Tạo bản sao để tránh SettingWithCopyWarning
            if len(books_df) < original_book_keys_count:
                self.logger.warning(f"Đã loại bỏ {original_book_keys_count - len(books_df)} bản ghi sách do book_key không hợp lệ sau khi làm sạch.")
            self.logger.info("Đã làm sạch cột 'book_key'")
        else:
            # Nếu cột book_key đã bị thiếu (sẽ raise ở _validate_schema), phần này sẽ không chạy tới
            self.logger.error("Cột 'book_key' không tồn tại sau schema validation. Không thể làm sạch book_key.")
            raise ValueError("Cột 'book_key' không tồn tại sau schema validation.") # Hoặc xử lý khác tùy mức độ lỗi
        
        # 5. Xử lý giá trị thiếu và chuyển đổi kiểu dữ liệu cho các cột số
        # edition_count và first_publish_year có thể là NaN nếu không có dữ liệu gốc
        for col in ['edition_count', 'first_publish_year']:
            if col in books_df.columns:
                # Ép kiểu số, biến đổi lỗi thành NaN, sau đó điền 0 nếu NaN
                books_df[col] = pd.to_numeric(books_df[col], errors='coerce').fillna(0).astype(int)
                self.logger.debug(f"Đã chuyển đổi '{col}' sang int và xử lý NaN thành 0.")
            else:
                self.logger.warning(f"Cột '{col}' không tồn tại trong Books DataFrame. Sẽ bỏ qua xử lý kiểu và giá trị thiếu.")
                # Nếu cột không bắt buộc nhưng cần cho transform, bạn có thể tạo cột với giá trị 0
                books_df[col] = np.nan # Gán NaN nếu cột thiếu để range validation xử lý

        is_valid_range, range_report = self._validate_range(books_df, books_range_rules)
        validation_report["range_validation"] = {"is_valid": is_valid_range, "report": range_report}
        
        # Xử lý các bản ghi lỗi phạm vi (ví dụ: điền giá trị mặc định hoặc loại bỏ)
        if not is_valid_range and 'first_publish_year' in range_report.get('invalid_value_columns', []):            
            # b) Điền giá trị mặc định (ví dụ: năm hiện tại hoặc 0)
            # Tạo mặt nạ cho các giá trị không hợp lệ
            invalid_years_mask = ~pd.to_numeric(books_df['first_publish_year'], errors='coerce').between(0, current_year, inclusive='both').fillna(False)
            if invalid_years_mask.any():
                books_df.loc[invalid_years_mask, 'first_publish_year'] = -99 # Thay thế bằng 0 hoặc None, hoặc năm hiện tại
                self.logger.warning(f"Đã thay thế {invalid_years_mask.sum()} giá trị 'first_publish_year' ngoài phạm vi bằng -99.")

        #chuyển đổi các cột số sang kiểu int (sau khi xử lý NaN/range)
        for col in ['edition_count', 'first_publish_year']:
            if col in books_df.columns:
                # Sau khi validate range và xử lý các giá trị ngoài phạm vi,
                # có thể có NaN từ pd.to_numeric trước đó hoặc do xử lý range.
                # Điền NaN bằng 0 và chuyển sang int.
                books_df[col] = books_df[col].fillna(0).astype(int)
                self.logger.debug(f"Final conversion of '{col}' to int after range check.")

        # 6. Xác thực tính duy nhất của book_key đã được làm sạch
        is_unique_id, unique_report = self._validate_unique(books_df, books_unique_cols)
        validation_report["unique_validation"] = {"is_valid": is_unique_id, "report": unique_report}
        if not is_unique_id:
            self.logger.warning("Cột 'book_key' không duy nhất sau khi làm sạch. Sẽ giữ lại bản ghi đầu tiên của các bản trùng lặp.")
            # Loại bỏ các bản ghi trùng lặp, giữ lại bản ghi đầu tiên
            initial_len = len(books_df)
            books_df.drop_duplicates(subset=['book_key'], inplace=True, keep='first')
            self.logger.info(f"Đã loại bỏ {initial_len - len(books_df)} bản ghi sách trùng lặp dựa trên 'book_key'.")
        
        # 7. Cuối cùng, chọn các cột cần thiết cho bảng Books trong DB
        # Loại bỏ các cột không cần thiết cho bảng Books trong DB nếu có
        # (Chỉ giữ lại các cột sẽ đưa vào bảng Books của DB)
        final_books_cols = ['book_key', 'title', 'edition_count', 'first_publish_year', 'subject_name']
        books_df = books_df[final_books_cols].copy() # Chọn và tạo bản sao

        self.logger.info(f"Làm sạch và xác thực Books DataFrame hoàn tất. Tổng số bản ghi: {len(books_df)}")
        return (books_df, validation_report)
    
    def _clean_and_validate_authors(self, authors_df: pd.DataFrame, author_bio_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
        self.logger.info("Bắt đầu làm sạch và xác thực dữ liệu Author (Authors DataFrame)...")

        validation_report = {}

        if authors_df.empty and author_bio_df.empty:
            self.logger.warning("Cả Authors DataFrame (từ Subject API) và Author Bio DataFrame đều rỗng. Bỏ qua làm sạch và xác thực tác giả.")
            return pd.DataFrame(), validation_report
        
        # --- Bước làm sạch và chuẩn bị authors_df (từ Subject API) ---
        if authors_df.empty:
            self.logger.warning("Authors DataFrame (từ Subject API) rỗng. Không có liên kết sách-tác giả từ nguồn này.")
            processed_authors_from_subjects = pd.DataFrame(columns=['author_key', 'author_name', 'book_key'])
        else:
            if 'author_key' not in authors_df.columns:
                self.logger.critical("Cột 'author_key' không tồn tại trong Authors DataFrame từ Subject API.")
                raise ValueError("Cột 'author_key' không tồn tại trong Authors DataFrame từ Subject API.")
            if 'author_name' not in authors_df.columns:
                self.logger.critical("Cột 'author_name' không tồn tại trong Authors DataFrame từ Subject API.")
                raise ValueError("Cột 'author_name' không tồn tại trong Authors DataFrame từ Subject API.")
            
            # authors_required_cols = ['author_key', 'author_name'] # author_key đã được làm sạch trong ETLController
            # authors_column_types = {
            #     'author_key': 'object', 'author_name': 'object', 'book_key': 'object'
            # }
            # is_valid_author_schema, author_schema_report = self._validate_schema(
            #     authors_df, authors_required_cols, authors_column_types
            # )
            # validation_report["author_schema_validation"] = {"is_valid": is_valid_author_schema, "report": author_schema_report}

            original_len_authors_df = len(authors_df)
            authors_df['author_key'] = authors_df['author_key'].astype(str).str.replace('/authors/', '', regex=False).str.strip()
            authors_df = authors_df[authors_df['author_key'] != ''].copy()
            if len(authors_df) < original_len_authors_df:
                self.logger.warning(f"Đã loại bỏ {original_len_authors_df - len(authors_df)} bản ghi tác giả do 'author_key' không hợp lệ (rỗng sau làm sạch) từ Subject API.")
            self.logger.info("Đã làm sạch cột 'author_key' trong Authors DataFrame từ Subject API.")
            processed_authors_from_subjects = authors_df[['author_key','author_name']].copy().drop_duplicates(subset=['author_key'])

        # --- Bước làm sạch và chuẩn bị author_bio_df (từ Author API) ---
        if author_bio_df.empty:
            self.logger.warning("Author Bio DataFrame (từ Author API) rỗng. Không có thông tin nhân khẩu học chi tiết.")
            processed_author_bio_df = pd.DataFrame(columns=['author_key', 'author_name', 'personal_name', 'birth_date', 'death_date', 'bio', 'wikipedia_url', 'fuller_name'])
        else:
            # 1. Validate Schema cho Author Bio (chỉ kiểm tra các cột bắt buộc)
            bio_required_cols = ['author_key', 'author_name'] # author_key đã được làm sạch trong ETLController
            bio_column_types = {
                'author_key': 'object', 'author_name': 'object', 'personal_name': 'object',
                'birth_date': 'object', 'death_date': 'object', 'bio': 'object',
                'wikipedia_url': 'object', 'fuller_name': 'object'
            }
            is_valid_bio_schema, bio_schema_report = self._validate_schema(
                author_bio_df, bio_required_cols, bio_column_types
            )
            validation_report["bio_schema_validation"] = {"is_valid": is_valid_bio_schema, "report": bio_schema_report}
            
            # Làm sạch và chuẩn hoá author_key trong Author Bio Dataframe
            original_len_authors_df = len(author_bio_df)
            author_bio_df['author_key'] = author_bio_df['author_key'].astype(str).str.replace('/authors/', '', regex=False).str.strip()
            author_bio_df = author_bio_df[author_bio_df['author_key'] != ''].copy()
            if len(author_bio_df) < original_len_authors_df:
                self.logger.warning(f"Đã loại bỏ {original_len_authors_df - len(author_bio_df)} bản ghi tác giả do 'author_key' không hợp lệ (rỗng sau làm sạch) từ Subject API.")
            self.logger.info("Đã làm sạch cột 'author_key' trong Authors Bio DataFrame từ Subject API.")

            # Chuẩn hóa ngày tháng (birth_date, death_date)
            # 
                #self.csv_loader.put_to_csv_file(author_bio_df,"author_bio_processed.csv")
            author_bio_df = self._parse_various_dates(author_bio_df,['birth_date', 'death_date'])
            # 3. Chuẩn hóa cột 'bio' và 'wikipedia_url'
            if 'bio' in author_bio_df.columns:
                author_bio_df['bio'] = author_bio_df['bio'].apply(
                    lambda x: x['value'] if isinstance(x, dict) and 'value' in x else (x if isinstance(x, str) else None)
                )
                self.logger.debug("Đã chuẩn hóa cột 'bio' của Author Bio.")
            else:
                author_bio_df['bio'] = np.nan

            if 'wikipedia_url' in author_bio_df.columns:
                author_bio_df['wikipedia_url'] = author_bio_df['wikipedia_url'].apply(
                    lambda x: x if isinstance(x, str) else None
                )
            else:
                author_bio_df['wikipedia_url'] = np.nan
            
            # --- KIỂM TRA FORMAT TẠI ĐÂY ---
            # Định nghĩa các regex pattern
            author_format_patterns = {
                'author_key': r'^[a-zA-Z0-9]+$', # Chỉ chữ và số
                'wikipedia_url': r'^https?:\/\/(?:www\.)?[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}(?:\/[^#?]+)*(?:#[a-zA-Z0-9]+)?(?:\?[^#]+)?$' # Regex URL cơ bản
            }
            is_valid_format, format_report = self._validate_format(author_bio_df, author_format_patterns)
            validation_report["bio_format_validation"] = {"is_valid": is_valid_format, "report": format_report}

            # Xử lý các bản ghi lỗi format (ví dụ: gán null hoặc rỗng)
            if not is_valid_format:
                # Nếu author_key sai format, có thể làm rỗng để nó không được gộp đúng
                if 'author_key' in format_report.get('invalid_format_columns', []):
                    # Thay thế giá trị sai format bằng None hoặc rỗng
                    invalid_key_mask = ~author_bio_df['author_key'].astype(str).str.match(author_format_patterns['author_key']).fillna(False)
                    if invalid_key_mask.any():
                        self.logger.warning(f"Đã thay thế {invalid_key_mask.sum()} 'author_key' sai định dạng bằng NaN.")
                        author_bio_df.loc[invalid_key_mask, 'author_key'] = np.nan # Thay bằng NaN để sau này dropna() hoặc merge loại bỏ
                
                # Nếu wikipedia_url sai format, làm rỗng nó
                if 'wikipedia_url' in format_report.get('invalid_format_columns', []):
                    invalid_url_mask = ~author_bio_df['wikipedia_url'].astype(str).str.match(author_format_patterns['wikipedia_url']).fillna(False)
                    if invalid_url_mask.any():
                        self.logger.warning(f"Đã thay thế {invalid_url_mask.sum()} 'wikipedia_url' sai định dạng bằng NaN.")
                        author_bio_df.loc[invalid_url_mask, 'wikipedia_url'] = np.nan
            # --- KẾT THÚC BỔ SUNG KIỂM TRA FORMAT ---
            
            processed_author_bio_df = author_bio_df.copy()

        # --- Gộp dữ liệu tác giả từ hai nguồn ---
        # ... (code gộp dữ liệu đã có) ...
        if processed_authors_from_subjects.empty and processed_author_bio_df.empty:
            self.logger.warning("Không có dữ liệu tác giả nào sau khi xử lý từ cả hai nguồn. Trả về DataFrame tác giả rỗng.")
            return pd.DataFrame(), validation_report

        if processed_authors_from_subjects.empty:
            final_authors_df = processed_author_bio_df
            self.logger.info("Chỉ sử dụng dữ liệu tác giả từ Author Bio API do Authors DataFrame từ Subject API rỗng.")
        elif processed_author_bio_df.empty:
            final_authors_df = processed_authors_from_subjects
            self.logger.info("Chỉ sử dụng dữ liệu tác giả từ Subject API do Author Bio DataFrame rỗng.")
        else:
            final_authors_df = pd.merge(
                processed_authors_from_subjects,
                processed_author_bio_df,
                on=['author_key', 'author_name'], 
                how='outer',
                suffixes=('_sub', '_bio') 
            )
            for col in ['personal_name_sub', 'personal_name_bio']: # Kiểm tra các cột này có tồn tại trước khi thao tác
                if col in final_authors_df.columns:
                    final_authors_df['personal_name'] = final_authors_df.apply(
                        lambda row: row.get('personal_name_bio') if pd.notna(row.get('personal_name_bio')) else row.get('personal_name_sub'), axis=1
                    )
                    final_authors_df.drop(columns=[col], errors='ignore', inplace=True)
            self.logger.info("Đã gộp dữ liệu tác giả từ Subject API và Author API.")
        
        # Đảm bảo 'author_key' là duy nhất trong final_authors_df
        is_unique_author_key, unique_author_report = self._validate_unique(final_authors_df, ['author_key'])
        validation_report["unique_validation"] = {"is_valid": is_unique_author_key, "report": unique_author_report}
        if not is_unique_author_key:
            initial_len_final = len(final_authors_df)
            final_authors_df.drop_duplicates(subset=['author_key'], inplace=True, keep='first')
            self.logger.warning(f"Đã loại bỏ {initial_len_final - len(final_authors_df)} bản ghi Author trùng lặp dựa trên 'author_key' sau khi gộp.")

        # Cuối cùng, chọn và sắp xếp lại các cột để khớp với lược đồ DB Authors
        final_authors_cols = [
            'author_key', 'author_name', 'personal_name', 'birth_date', 'death_date',
            'bio', 'wikipedia_url', 'fuller_name'
        ]
        for col in final_authors_cols:
            if col not in final_authors_df.columns:
                final_authors_df[col] = np.nan

        final_authors_df = final_authors_df[final_authors_cols].copy()
        
        # Xử lý NaN thành None (hoặc rỗng) cho các cột TEXT để tải vào SQLite
        for col in ['author_name', 'personal_name', 'birth_date', 'death_date', 'bio', 'wikipedia_url', 'fuller_name']:
            if col in final_authors_df.columns:
                final_authors_df[col] = final_authors_df[col].replace({np.nan: None})
        
        self.logger.info(f"Làm sạch và xác thực Authors DataFrame hoàn tất. Tổng số bản ghi: {len(final_authors_df)}")
        return final_authors_df, validation_report
    
    def _create_genres_df(self, books_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
        """
        Tạo DataFrame cho bảng Genres từ subject_name trong Books DataFrame.
        Gán một genre_id duy nhất cho mỗi thể loại.

        Args:
            books_df (pd.DataFrame): DataFrame sách đã làm sạch (cần cột 'subject_name').

        Returns:
            tuple[pd.DataFrame, dict]: 
                - DataFrame 'Genres' với 'genre_id' và 'genre_name'.
                - Dictionary ánh xạ {genre_name: genre_id} để cập nhật Books DataFrame.
        """
        self.logger.info("Bắt đầu tạo DataFrame Genres...")

        genres_df = pd.DataFrame()
        genre_id_map = {}

        if books_df.empty or 'subject_name' not in books_df.columns:
            self.logger.warning("Books DataFrame rỗng hoặc thiếu cột 'subject_name'. Không thể tạo Genres DataFrame.")
            return genres_df, genre_id_map

        # Lấy các subject_name duy nhất
        unique_subject_names = books_df['subject_name'].dropna().unique()

        if unique_subject_names.size == 0:
            self.logger.warning("Không có subject_name hợp lệ nào trong Books DataFrame. Genres DataFrame sẽ rỗng.")
            return genres_df, genre_id_map

        # Tạo DataFrame Genres và gán genre_id tự tăng
        # (SQLite sẽ tự động xử lý auto-increment nếu cột là INTEGER PRIMARY KEY AUTOINCREMENT)
        # Ở đây chúng ta chỉ tạo ID tạm thời
        genres_df = pd.DataFrame(unique_subject_names, columns=['genre_name'])
        genres_df['genre_id'] = range(1, len(genres_df) + 1) # Tạo ID từ 1 trở lên

        # Tạo ánh xạ genre_name -> genre_id
        genre_id_map = genres_df.set_index('genre_name')['genre_id'].to_dict()

        self.logger.info(f"Đã tạo {len(genres_df)} bản ghi Genres.")
        return genres_df, genre_id_map
    
    def _add_genreId_to_books(self,books: pd.DataFrame, genre_id_map: dict) -> pd.DataFrame:
        """
        Thêm cột 'genre_id' vào Books DataFrame dựa trên 'subject_name' và ánh xạ genre_id.

        Args:
            books (pd.DataFrame): DataFrame sách đã làm sạch (cần cột 'subject_name').
            genre_id_map (dict): Dictionary ánh xạ {genre_name: genre_id}.

        Returns:
            pd.DataFrame: Books DataFrame với cột 'genre_id' đã được thêm và 'subject_name' đã bị xóa.
        """
        if not books.empty and genre_id_map and 'subject_name' in books.columns:
            books['genre_id'] = books['subject_name'].map(genre_id_map)
            books['genre_id'].fillna(value=np.nan, inplace=True)
            books['genre_id'] = books['genre_id'].astype('Int64')
            books['genre_id'].fillna(value=-1, inplace=True) # default to -1 if not available
            books.drop(columns=['subject_name'], inplace=True)
            self.logger.info("Đã cập nhật Books data frame với 'genre_id' và deleted column subject_name")
        else:
            self.logger.warning("Không thể cập nhật 'genre_id' vào Books DataFrame do books_df hoặc genres_df rỗng, hoặc thiếu 'subject_name'.") 
        return books
    
    def _create_book_authors_df(self, book_author_df: pd.DataFrame) -> pd.DataFrame:
        """
        Tạo DataFrame cho bảng liên kết BookAuthors.
        Làm sạch book_key và author_key.

        Args:
            book_author_df (pd.DataFrame): DataFrame 'authors' từ Subject API (chứa book_key, author_key).

        Returns:
            pd.DataFrame: DataFrame 'BookAuthors' đã làm sạch và sẵn sàng cho DB.
            Raises ValueError nếu thiếu các cột bắt buộc.
        """
        self.logger.info("Bắt đầu tạo DataFrame BookAuthors...")

        final_book_authors_df = pd.DataFrame()

        if book_author_df.empty:
            self.logger.warning("Book_Author DataFrame đầu vào rỗng. Không thể tạo BookAuthors DataFrame.")
            return final_book_authors_df

        # Định nghĩa các cột bắt buộc cho bảng liên kết
        required_cols = ['book_key', 'author_key']
        if not all(col in book_author_df.columns for col in required_cols):
            missing_cols = [col for col in required_cols if col not in book_author_df.columns]
            self.logger.critical(f"Thiếu các cột bắt buộc trong Book_Author DataFrame: {', '.join(missing_cols)}.")
            raise ValueError(f"Thiếu các cột bắt buộc trong Book_Author DataFrame: {', '.join(missing_cols)}.")

        # --- Làm sạch book_key ---
        original_len_book_author = len(book_author_df)
        book_author_df['book_key'] = book_author_df['book_key'].astype(str).str.replace('/works/', '', regex=False).str.strip()
        book_author_df = book_author_df[book_author_df['book_key'] != ''].copy() # Loại bỏ bản ghi có book_key rỗng
        if len(book_author_df) < original_len_book_author:
            self.logger.warning(f"Đã loại bỏ {original_len_book_author - len(book_author_df)} bản ghi BookAuthors do 'book_key' không hợp lệ sau khi làm sạch.")
        
        # --- Làm sạch author_key ---
        original_len_book_author_after_book_key_clean = len(book_author_df)
        book_author_df['author_key'] = book_author_df['author_key'].astype(str).str.replace('/authors/', '', regex=False).str.strip()
        book_author_df = book_author_df[book_author_df['author_key'] != ''].copy() # Loại bỏ bản ghi có author_key rỗng
        if len(book_author_df) < original_len_book_author_after_book_key_clean:
            self.logger.warning(f"Đã loại bỏ {original_len_book_author_after_book_key_clean - len(book_author_df)} bản ghi BookAuthors do 'author_key' không hợp lệ sau khi làm sạch.")
        
        self.logger.info("Đã làm sạch 'book_key' và 'author_key' trong BookAuthors DataFrame.")

        # Đảm bảo tính duy nhất của cặp (book_key, author_key)
        initial_len_ba_df = len(book_author_df)
        book_author_df.drop_duplicates(subset=['book_key', 'author_key'], inplace=True)
        if len(book_author_df) < initial_len_ba_df:
            self.logger.warning(f"Đã loại bỏ {initial_len_ba_df - len(book_author_df)} bản ghi BookAuthors trùng lặp.")

        final_book_authors_df = book_author_df[['book_key', 'author_key']].copy()

        self.logger.info(f"Đã tạo BookAuthors DataFrame hoàn tất. Tổng số bản ghi: {len(final_book_authors_df)}")
        return final_book_authors_df
    
    def _clean_and_validate_sales(self, sales_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
        """
        Làm sạch và xác thực dữ liệu bán hàng (Sales DataFrame).

        Args:
            sales_df (pd.DataFrame): DataFrame chứa dữ liệu bán hàng thô từ Extractor.

        Returns:
            tuple[pd.DataFrame, dict]: (DataFrame Sales đã làm sạch, Báo cáo validation tổng hợp).
            Raises ValueError nếu có lỗi schema không thể khắc phục.
        """
        self.logger.info("Bắt đầu làm sạch và xác thực dữ liệu Bán hàng (Sales DataFrame)...")

        # Báo cáo validation tổng hợp cho Sales
        validation_report = {}

        # 1. Kiểm tra DataFrame đầu vào rỗng
        if sales_df.empty:
            self.logger.warning("Sales DataFrame đầu vào rỗng. Bỏ qua làm sạch và xác thực.")
            return pd.DataFrame(), validation_report

        # 2. Đổi tên cột để khớp với lược đồ DB
        sales_df.rename(columns={
            'BookId': 'book_key',
            'Date Sold': 'date_sold',
            'Amount Sold': 'amount_sold',
            'Price': 'price'
        }, inplace=True)
        self.logger.info("Đã đổi tên cột trong Sales DataFrame.")

        # 3. Định nghĩa Schema và Quy tắc Validation cho Sales
        sales_required_cols = ['book_key', 'date_sold', 'amount_sold', 'price'] # Tất cả là bắt buộc
        sales_column_types = {
            'book_key': 'object',
            'date_sold': 'object',
            'amount_sold': 'int64',
            'price': 'float64'
        }
        # Định nghĩa ngày hiện tại để kiểm tra ngày bán không ở tương lai
        current_date = datetime.date.today() # Lấy ngày hiện tại
        sales_range_rules = {
            'amount_sold': (1, np.inf), # Số lượng bán phải > 0
            'price': (0.01, np.inf), # Giá phải > 0.01
            'date_sold': (datetime.date(1000, 1, 1), current_date) # Ngày bán không trước 1900 và không sau ngày hiện tại
        }
        sales_format_patterns = {
            'date_sold': r'^\d{4}-\d{2}-\d{2}$' # Định dạng YYYY-MM-DD
        }

        # 4. Validate Schema cơ bản (cột bắt buộc và null)
        is_valid_schema, schema_report = self._validate_schema(sales_df, sales_required_cols, sales_column_types)
        validation_report["schema_validation"] = {"is_valid": is_valid_schema, "report": schema_report}
        # _validate_schema đã tự raise ValueError nếu thiếu cột bắt buộc/null


        # 5. Làm sạch book_key (loại bỏ tiền tố '/works/' nếu có và drop row nếu rỗng)
        if 'book_key' in sales_df.columns:
            original_book_keys_count = len(sales_df)
            sales_df['book_key'] = sales_df['book_key'].astype(str).str.replace('/works/', '', regex=False).str.strip()
            
            # --- Drop hàng nếu book_key rỗng sau khi làm sạch ---
            # Đây là khóa (FK) nên nếu rỗng, bản ghi không có ý nghĩa
            sales_df_cleaned = sales_df[sales_df['book_key'] != ''].copy()
            if len(sales_df_cleaned) < original_book_keys_count:
                self.logger.warning(f"Đã loại bỏ {original_book_keys_count - len(sales_df_cleaned)} bản ghi Sales do 'book_key' không hợp lệ (rỗng sau làm sạch).")
            self.logger.info("Đã làm sạch cột 'book_key' trong Sales DataFrame.")
        else:
            self.logger.error("Cột 'book_key' không tồn tại sau schema validation. Không thể làm sạch book_key.")
            raise ValueError("Cột 'book_key' không tồn tại sau schema validation.")
        
        # Tiếp tục làm việc với sales_df_cleaned sau khi drop các hàng không hợp lệ
        sales_df = sales_df_cleaned


        # 6. Xử lý giá trị thiếu và chuyển đổi kiểu dữ liệu cho các cột ngày tháng và số
        # date_sold
        if 'date_sold' in sales_df.columns:
            # Chuyển đổi sang datetime, sau đó về YYYY-MM-DD
            sales_df['date_sold'] = pd.to_datetime(sales_df['date_sold'], errors='coerce')
            
            # --- Điền giá trị mặc định cho ngày tháng không hợp lệ ---
            # Sau khi coerce, các ngày không hợp lệ sẽ là NaT (Not a Time)
            invalid_dates_mask = sales_df['date_sold'].isna()
            sales_df['date_sold'] = sales_df['date_sold'].dt.strftime('%Y-%m-%d')
            if invalid_dates_mask.any():
                default_date_str = "1000-01-01" # Hoặc "1900-01-01"
                self.logger.warning(f"Đã có {invalid_dates_mask.sum()} giá trị không hợp lệ trong cột 'date_sold' được thay bằng '{default_date_str}'.")
                #sales_df.loc[invalid_dates_mask, 'date_sold'] = pd.to_datetime(default_date_str) # Gán lại thành đối tượng datetime --> sẽ lỗi nếu là năm 1000
                sales_df.loc[invalid_dates_mask, 'date_sold'] = default_date_str
            
            # Chuyển lại thành chuỗi YYYY-MM-DD cho DB (sau khi xử lý NaT)
            #sales_df['date_sold'] = sales_df['date_sold'].dt.strftime('%Y-%m-%d')
            self.logger.debug("Đã chuẩn hóa cột 'date_sold' của Sales DataFrame.")
        else:
            self.logger.warning("Cột 'date_sold' không tồn tại trong Sales DataFrame. Sẽ điền giá trị mặc định.")
            sales_df['date_sold'] = "1000-01-01" # Điền giá trị mặc định

        # amount_sold, price
        for col in ['amount_sold', 'price']:
            if col in sales_df.columns:
                sales_df[col] = pd.to_numeric(sales_df[col], errors='coerce')
                
                # --- Điền giá trị mặc định 0 cho NaN ---
                if sales_df[col].isnull().any():
                    self.logger.warning(f"Cột '{col}' có giá trị NaN. Thay thế bằng 0.")
                    sales_df[col] = sales_df[col].fillna(0)

                # Ép kiểu sau khi xử lý NaN
                if col == 'amount_sold':
                    sales_df[col] = sales_df[col].astype(int)
                elif col == 'price':
                    sales_df[col] = sales_df[col].astype(float)
                self.logger.debug(f"Đã chuyển đổi '{col}' sang dạng số và xử lý NaN.")
            else:
                self.logger.warning(f"Cột '{col}' không tồn tại trong Sales DataFrame. Sẽ điền giá trị mặc định.")
                if col == 'amount_sold': sales_df[col] = 0
                elif col == 'price': sales_df[col] = 0.0

        # 7. Validate Format (cho date_sold)
        # Sẽ chạy trên các giá trị đã được chuyển đổi thành YYYY-MM-DD
        is_valid_format, format_report = self._validate_format(sales_df, sales_format_patterns)
        validation_report["format_validation"] = {"is_valid": is_valid_format, "report": format_report}

        if not is_valid_format and 'date_sold' in format_report.get('invalid_format_columns', []):
            # Các giá trị sai định dạng sau chuyển đổi sẽ là rỗng nếu _validate_format check không null
            # Chúng ta đã điền giá trị mặc định ở trên, nên phần này có thể không cần thiết nữa
            # hoặc để đảm bảo rằng default_date_str cũng được validate format
            # Nếu default_date_str luôn đúng format, thì block này chỉ bắt lỗi gốc.
            pass


        # 8. Validate Range (cho amount_sold, price, và date_sold)
        # date_sold cần được kiểm tra phạm vi sau khi chuyển đổi sang datetime object trong Python
        # nhưng _validate_range mong đợi giá trị số hoặc chuỗi để pd.to_numeric.
        # Chúng ta đã chuẩn hóa date_sold thành chuỗi 'YYYY-MM-DD', nó sẽ được kiểm tra như chuỗi trong _validate_range
        
        # Để _validate_range xử lý date_sold dưới dạng ngày, chúng ta cần truyền nó dưới dạng datetime.date objects
        # hoặc chuyển rules trong _validate_range để so sánh chuỗi ngày
        # Đơn giản hơn: đảm bảo logic trong _validate_range xử lý đúng khi nhận tuple date.
        
        # Định nghĩa lại range rule cho date_sold để khớp với string format
        # current_date_str = datetime.date.today().strftime('%Y-%m-%d')
        # earliest_date_str = "1000-01-01"
        # sales_range_rules['date_sold'] = (earliest_date_str, current_date_str) # So sánh chuỗi

        is_valid_range, range_report = self._validate_range(sales_df, sales_range_rules)
        validation_report["range_validation"] = {"is_valid": is_valid_range, "report": range_report}
        
        if not is_valid_range:
            # Xử lý các giá trị ngoài phạm vi
            if 'amount_sold' in range_report.get('invalid_value_columns', []):
                invalid_amount_mask = ~pd.to_numeric(sales_df['amount_sold'], errors='coerce').between(0, np.inf, inclusive='both').fillna(False)
                if invalid_amount_mask.any():
                    self.logger.warning(f"Đã thay thế {invalid_amount_mask.sum()} 'amount_sold' ngoài phạm vi (<=0) bằng 0.")
                    sales_df.loc[invalid_amount_mask, 'amount_sold'] = 0
            if 'price' in range_report.get('invalid_value_columns', []):
                invalid_price_mask = ~pd.to_numeric(sales_df['price'], errors='coerce').between(0.00, np.inf, inclusive='both').fillna(False)
                if invalid_price_mask.any():
                    self.logger.warning(f"Đã thay thế {invalid_price_mask.sum()} 'price' ngoài phạm vi (<=0) bằng 0.0.")
                    sales_df.loc[invalid_price_mask, 'price'] = 0.0
            
            # --- Xử lý date_sold ngoài phạm vi ---
            if 'date_sold' in range_report.get('invalid_value_columns', []):
                # Các ngày không hợp lệ ở đây là ngày trong tương lai hoặc quá khứ xa xôi
                # Chúng ta đã chuyển thành string YYYY-MM-DD
                # Logic trong _validate_range dùng pd.to_numeric().between()
                # Đối với ngày tháng, ta cần so sánh chuỗi hoặc chuyển lại về datetime object tạm thời.
                
                # Tạm thời chuyển date_sold về datetime object để so sánh phạm vi ngày
                temp_date_series = pd.to_datetime(sales_df['date_sold'], errors='coerce')
                
                # Lọc các ngày quá khứ (nhỏ hơn 1900-01-01) HOẶC tương lai (lớn hơn current_date)
                invalid_date_range_mask = (temp_date_series < datetime.datetime(1000, 1, 1)) | \
                                          (temp_date_series > datetime.datetime.now()) # So sánh với datetime object
                
                if invalid_date_range_mask.any():
                    default_date_str = "1000-01-01"
                    self.logger.warning(f"Đã thay thế {invalid_date_range_mask.sum()} 'date_sold' ngoài phạm vi hợp lệ bằng '{default_date_str}'.")
                    sales_df.loc[invalid_date_range_mask, 'date_sold'] = default_date_str
            # ----------------------------------------------------

        # 9. Cuối cùng, chọn các cột cần thiết cho bảng Sales trong DB
        final_sales_cols = ['book_key', 'date_sold', 'amount_sold', 'price']
        
        # --- THAY ĐỔI Ở ĐÂY: Lọc bỏ các hàng có book_key rỗng/NaN sau mọi bước xử lý ---
        # book_key là NOT NULL trong DB và đã drop các hàng rỗng sau bước 5,
        # nhưng phòng trường hợp lỗi xảy ra sau đó làm rỗng book_key.
        sales_df = sales_df.dropna(subset=['book_key']).copy() # Loại bỏ các hàng có book_key là NaN/None
        if sales_df.empty:
            self.logger.warning("Sales DataFrame trống sau khi loại bỏ các bản ghi không có 'book_key' hợp lệ.")
            return pd.DataFrame(), validation_report

        sales_df = sales_df[final_sales_cols].copy()
        

        self.logger.info(f"Làm sạch và xác thực Sales DataFrame hoàn tất. Tổng số bản ghi: {len(sales_df)}")
        return sales_df, validation_report
