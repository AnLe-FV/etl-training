import pandas as pd

class ETLSupplementor:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger

    def add_total_revenue(self, merged_sales_df: pd.DataFrame)  -> pd.DataFrame:
        self.logger.info("Bắt đầu tạo derived column total_revenue in sales data...")
        if merged_sales_df.empty:
            self.logger.warning("Sales DataFrame rỗng. Không có dữ liệu bán hàng để kết hợp. Trả về DataFrame rỗng.")
            return pd.DataFrame()
         # Kiểm tra sự tồn tại của các cột cần thiết
        required_calc_cols = ['amount_sold', 'price']
        if not all(col in merged_sales_df.columns for col in required_calc_cols):
            #missing_cols = [col for col in required_calc_cols if col not in merged_sales_df.columns]
            self.logger.warning(f"Thiếu các cột cần thiết để tính 'total_revenue'. Cột 'total_revenue' sẽ được khởi tạo bằng 0.")
            merged_sales_df['total_revenue'] = 0.0 # Khởi tạo cột với giá trị 0.0 nếu thiếu
            return merged_sales_df.copy() # Trả về bản sao để tránh tác dụng phụ
        
        # Đảm bảo các cột là số và không có NaN trước khi tính toán
        # Điều này là phòng thủ, mặc dù DataPreprocessor đã xử lý NaN/kiểu
        merged_sales_df['amount_sold'] = pd.to_numeric(merged_sales_df['amount_sold'], errors='coerce').fillna(0).astype(int)
        merged_sales_df['price'] = pd.to_numeric(merged_sales_df['price'], errors='coerce').fillna(0.0).astype(float)
        # Tính total_item_revenue
        merged_sales_df['total_revenue'] = merged_sales_df['amount_sold'] * merged_sales_df['price']
        self.logger.info("Đã tính toán 'total_revenue' cho các bản ghi book inside sales")
        return merged_sales_df.copy()
    
class DataEnricher:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger

    def calculate_revenue_by_genre(self, merged_sales_df)-> pd.DataFrame:
        """
        Tính doanh thu cho mỗi genre
        
        Args:
            df (pd.DataFrame): DataFrame chứa sales data đã có revenue và genre_id cho mỗi đầu sách 
            
        Returns:
            pd.DataFrame: DataFrame với thống kê revenue cho mối genre, gồm genre_id và genre_revenue
        """
        if merged_sales_df.empty:
            self.logger.warning("Sales DataFrame rỗng. Không có dữ liệu bán hàng để kết hợp. Trả về DataFrame rỗng.")
            return pd.DataFrame()

        # cần phải dropna những record mà genre_id là NaN trước khi group by
        merged_sales_df = merged_sales_df.dropna(subset=['genre_id'])

        if not 'genre_id' in merged_sales_df.columns :
            self.logger.warning(f"Thiếu cột 'genre_id'. Return empty result.")
            return pd.DataFrame()

        # cần kiểm tra cột total_revenue có tồn tại
        if not 'total_revenue' in merged_sales_df.columns :
            self.logger.warning(f"Thiếu cột cần thiết để tính 'genre_revenue'. Cột 'total_revenue' sẽ được khởi tạo bằng 0.")
            raise ValueError(f"Missing required columns for genre revenue calculation: total_revenue not found")
            #return merged_sales_df.copy() 
        # Group by 'genre_id' and calculate sum of total_revenue, renaming the result to 'total_genre_revenue'
        genre_revenue_df = merged_sales_df.groupby('genre_id').agg(total_genre_revenue=('total_revenue', 'sum')).reset_index()

        genre_revenue_df['total_genre_revenue'] = pd.to_numeric(genre_revenue_df['total_genre_revenue'], errors='coerce').astype(float)
        return genre_revenue_df.copy()
    
    def add_genre_revenue(self, genre_df, genre_revenue_df) -> pd.DataFrame:
        if genre_df.empty:
            self.logger.warning("Genre DataFrame rỗng. Không thể kết hợp. Abort")
            raise ValueError(f"Genre df is empty")
        if genre_revenue_df.empty:
            self.logger.warning("Genre Revenue DataFrame rỗng. Không có dữ liệu để merge. Trả về DataFrame với 0 revenue.")
            genre_df['total_genre_revenue'] = 0.0
        
        if not 'genre_id' in genre_revenue_df.columns :
            self.logger.warning(f"Thiếu cột 'genre_id'. Return result with 0 revenue")
            genre_df['total_genre_revenue'] = 0.0
        added_genre_df = pd.merge(genre_df,genre_revenue_df,
                                  on="genre_id", how='left')
        if 'total_genre_revenue' in added_genre_df:
            added_genre_df['total_genre_revenue'] = pd.to_numeric(added_genre_df['total_genre_revenue'],errors='coerce').fillna(0.0) 
        else:
            self.logger.warning("Cột 'total_genre_revenue' không tồn tại trong DataFrame sau gộp. Khởi tạo bằng 0.")
            added_genre_df['total_genre_revenue'] = 0.0
        #self.logger.info(f"Hoàn tất kết hợp Genre và Genre Revenue. Kết quả sau gộp: {added_genre_df.head()}")
        self.logger.info(f"Hoàn tất kết hợp Genre và Genre Revenue. Made: {len(added_genre_df)} records")
        return added_genre_df.copy()
    
    def cal_works_count_by_author(self,book_author_df)-> pd.DataFrame:
        """
        Tính số books cho mỗi author
        Args:
            book_author_df (pd.DataFrame): DataFrame chứa mapping book_key và author_key       
        Returns:
            pd.DataFrame: DataFrame với thống kê số book viết bởi mối Author, gồm author_key và works_count
        """
        if book_author_df.empty:
            self.logger.warning("Book_Author DataFrame rỗng. Cannot calculate works_count. Abort")
            raise ValueError(f"Book_Author DataFrame is empty")
         # Kiểm tra sự tồn tại của các cột cần thiết
        required_calc_cols = ['book_key', 'author_key']
        if not all(col in book_author_df.columns for col in required_calc_cols):
            self.logger.warning(f"Thiếu các cột cần thiết để tính 'works_count'. Cannot proceed")
            raise ValueError(f"Book_Author DataFrame doesn't have needed columns: book_key', 'author_key")
        author_book_counts = book_author_df.groupby('author_key')['book_key'].nunique().reset_index()
        author_book_counts.rename(columns={'book_key': 'works_count'}, inplace=True)
        # Đảm bảo works_count là số nguyên
        author_book_counts['works_count'] = pd.to_numeric(author_book_counts['works_count'], errors='coerce').fillna(0).astype(int)

        self.logger.info(f"Đã tính toán 'works_count'. {author_book_counts.head()}")
        return author_book_counts.copy()
    
    def add_works_count_to_author(self,author_bio_df,author_book_counts)-> pd.DataFrame:
        if author_bio_df.empty:
            self.logger.critical("Author Bio DataFrame rỗng. Không thể kết hợp. Abort")
            raise ValueError(f"Author Bio DataFrame is empty")
        if author_book_counts.empty:
            self.logger.warning("Author Book count DataFrame rỗng. Không có dữ liệu để merge. Trả về DataFrame với 0 Work count.")
            author_bio_df['works_count'] = 0
            return author_bio_df.copy()
        if not 'author_key' in author_book_counts.columns :
            self.logger.warning(f"Thiếu cột 'author_key'. Return result with 0 works_count")
            author_bio_df['works_count'] = 0
            return author_bio_df.copy()
        
        added_works_count_df = pd.merge(author_bio_df,author_book_counts,
                                  on="author_key", how='left')
        if 'works_count' in added_works_count_df:
            added_works_count_df['works_count'] = pd.to_numeric(added_works_count_df['works_count'],errors='coerce').fillna(0).astype(int)
        else:
            self.logger.warning("Cột 'works_count' không tồn tại trong DataFrame sau gộp. Khởi tạo bằng 0")
            added_works_count_df['works_count'] = 0
        self.logger.info(f"Hoàn tất kết hợp Author Bio và Author Book counts. Made : {len(added_works_count_df)} records")
        return added_works_count_df.copy()
    


        

    



