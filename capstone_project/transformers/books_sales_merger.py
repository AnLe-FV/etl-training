import pandas as pd

class BookSalesMerger:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger

    def merge_books_with_sales(self, books_df: pd.DataFrame, sales_df: pd.DataFrame) -> pd.DataFrame:
        """
        Kết hợp dữ liệu sách đã làm sạch với dữ liệu bán hàng.

        Args:
            books_df (pd.DataFrame): DataFrame sách đã làm sạch (cần 'book_key', 'title', 'genre_id', etc.).
            sales_df (pd.DataFrame): DataFrame bán hàng đã làm sạch (cần 'book_key', 'date_sold', etc.).

        Returns:
            pd.DataFrame: DataFrame đã gộp chứa thông tin sách và bán hàng.
            Trả về DataFrame rỗng nếu không thể gộp một cách hợp lệ.
        """
        self.logger.info("Bắt đầu kết hợp Books và Sales data...")

        # 1. Kiểm tra DataFrame đầu vào rỗng
        if books_df.empty:
            self.logger.warning("Books DataFrame rỗng. Không thể kết hợp sách với bán hàng. Trả về DataFrame bán hàng gốc.")
            return sales_df.copy() # Trả về bản sao của sales_df nếu không có books
        if sales_df.empty:
            self.logger.warning("Sales DataFrame rỗng. Không có dữ liệu bán hàng để kết hợp. Trả về DataFrame rỗng.")
            return pd.DataFrame()

        # 2. Kiểm tra cột khóa chung
        if 'book_key' not in books_df.columns:
            self.logger.critical("Books DataFrame thiếu cột 'book_key'. Không thể merge.")
            raise ValueError("Books DataFrame thiếu cột 'book_key' sau làm sạch.")
        if 'book_key' not in sales_df.columns:
            self.logger.critical("Sales DataFrame thiếu cột 'book_key' bắt buộc. Không thể merge.")
            raise ValueError("Sales DataFrame thiếu cột 'book_key' bắt buộc.")

        # 3. Thực hiện phép gộp
        # Sử dụng left join để giữ tất cả books, thêm thông tin sales
        merged_books_sales_df = pd.merge(
            books_df,
            sales_df,
            #books_df[['book_key', 'title', 'edition_count', 'first_publish_year', 'genre_id', 'subject_name']], # Lấy các cột sách cần thiết
            on='book_key',
            how='left'
        )
        self.logger.info(f"Đã gộp {len(books_df)} Books với thông tin Sales.")

        # 4. Xử lý các cuốn sách không tìm thấy giao dịch bán hàng (cột sales là NaN)
        # Tính toán 'total_item_revenue'
        # Sử dụng pd.to_numeric để an toàn hơn và fillna cho các cột số
        # Kiểm tra sự tồn tại của cột trước khi thao tác
        if 'amount_sold' in merged_books_sales_df.columns: # Dùng tên cột gốc từ sales_df để tính
            # Đảm bảo là số, điền 0 nếu NaN (có thể do sách không có sales)
            merged_books_sales_df['amount_sold'] = pd.to_numeric(merged_books_sales_df['amount_sold'], errors='coerce').fillna(0)
        else:
            self.logger.warning("Cột 'Amount Sold' không tồn tại trong DataFrame sau gộp. Khởi tạo bằng 0.")
            merged_books_sales_df['amount_sold'] = 0

        if 'price' in merged_books_sales_df.columns: # Dùng tên cột gốc từ sales_df để tính
            merged_books_sales_df['price'] = pd.to_numeric(merged_books_sales_df['price'], errors='coerce').fillna(0.0)
        else:
            self.logger.warning("Cột 'Price' không tồn tại trong DataFrame sau gộp. Khởi tạo bằng 0.0.")
            merged_books_sales_df['price'] = 0.0

        # Xử lý các cột sales khác (date_sold) nếu chúng có thể là NaN
        # date_sold được khai báo là NOT NULL trong DB
        if 'date_sold' in merged_books_sales_df.columns: # Dùng tên cột gốc từ sales_df
            # Nếu không có sales, 'Date Sold' sẽ là NaN (hoặc None)
            # Điền giá trị mặc định '0000-00-00' cho những sách chưa có giao dịch bán hàng
            merged_books_sales_df['date_sold'].fillna('1000-01-01', inplace=True)
        else:
            self.logger.warning("Cột 'Date Sold' không tồn tại trong DataFrame sau gộp. Khởi tạo bằng '0000-00-00'.")
            merged_books_sales_df['date_sold'] = '1000-01-01'

        self.logger.info(f"Hoàn tất kết hợp Books và Sales. Tổng số bản ghi sau gộp: {len(merged_books_sales_df)}")
        return merged_books_sales_df 
    

    def join_sales_with_book(self, books_df: pd.DataFrame, sales_df: pd.DataFrame) -> pd.DataFrame:
        """
        Kết hợp dữ liệu sách đã làm sạch với dữ liệu bán hàng.

        Args:
            books_df (pd.DataFrame): DataFrame sách đã làm sạch (cần 'book_key', 'title', 'genre_id', etc.).
            sales_df (pd.DataFrame): DataFrame bán hàng đã làm sạch (cần 'book_key', 'date_sold', etc.).

        Returns:
            pd.DataFrame: DataFrame đã gộp chứa thông tin sách và bán hàng.
            Trả về DataFrame rỗng nếu không thể gộp một cách hợp lệ.
        """
        self.logger.info("Bắt đầu kết hợp Books và Sales data...")

        # 1. Kiểm tra DataFrame đầu vào rỗng
        if books_df.empty:
            self.logger.warning("Books DataFrame rỗng. Không thể kết hợp sách với bán hàng. Trả về DataFrame bán hàng gốc.")
            return sales_df.copy() # Trả về bản sao của sales_df nếu không có books
        if sales_df.empty:
            self.logger.warning("Sales DataFrame rỗng. Không có dữ liệu bán hàng để kết hợp. Trả về DataFrame rỗng.")
            return pd.DataFrame()

        # 2. Kiểm tra cột khóa chung
        if 'book_key' not in books_df.columns:
            self.logger.critical("Books DataFrame thiếu cột 'book_key'. Không thể merge.")
            raise ValueError("Books DataFrame thiếu cột 'book_key' sau làm sạch.")
        if 'book_key' not in sales_df.columns:
            self.logger.critical("Sales DataFrame thiếu cột 'book_key' bắt buộc. Không thể merge.")
            raise ValueError("Sales DataFrame thiếu cột 'book_key' bắt buộc.")

        # 3. Thực hiện phép gộp
        # Sử dụng left join để giữ tất cả books, thêm thông tin sales
        merged_sales_book_df = pd.merge(
            sales_df,
            books_df,
            #books_df[['book_key', 'title', 'edition_count', 'first_publish_year', 'genre_id', 'subject_name']], # Lấy các cột sách cần thiết
            on='book_key',
            how='left'
        )
        self.logger.info(f"Đã gộp {len(sales_df)} giao dịch Sales với thông tin Book.")

        # 4. Xử lý các cuốn sách không tìm thấy giao dịch bán hàng (cột sales là NaN)
        # Tính toán 'total_item_revenue'
        # Sử dụng pd.to_numeric để an toàn hơn và fillna cho các cột số
        # Kiểm tra sự tồn tại của cột trước khi thao tác
        if 'title' in merged_sales_book_df.columns:
            # fill "Unknown" if not available
            merged_sales_book_df['title'].fillna('Unknown',inplace=True)
        else:
            self.logger.warning("Cột 'titlle' không tồn tại trong DataFrame sau gộp. Default to Unknown.")
            merged_sales_book_df['title'] = 'Unknown'

        if 'edition_count' in merged_sales_book_df.columns: # Dùng tên cột gốc từ sales_df để tính
            merged_sales_book_df['edition_count'] = pd.to_numeric(merged_sales_book_df['edition_count'], errors='coerce').fillna(0).astype(int)
        else:
            self.logger.warning("Cột 'Edition_count' không tồn tại trong DataFrame sau gộp. Khởi tạo bằng 0.")
            merged_sales_book_df['edition_count'] = 0

        if 'first_publish_year' in merged_sales_book_df.columns: 
            merged_sales_book_df['first_publish_year'] = pd.to_numeric(merged_sales_book_df['first_publish_year'], errors='coerce').fillna(-1).astype(int)
        else:
            self.logger.warning("Cột 'first_publish_year' không tồn tại trong DataFrame sau gộp. Khởi tạo bằng -1")
            merged_sales_book_df['first_publish_year'] = -1  

        self.logger.info(f"Hoàn tất kết hợp Sales và Books. Tổng số bản ghi sau gộp: {len(merged_sales_book_df)}")
        return merged_sales_book_df