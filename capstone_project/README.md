# Dự án ETL Sách và Doanh Thu (Open Library & Sales Data)

## Mục lục
1. [Giới thiệu](#1-giới-thiệu)
2. [Mục tiêu Dự án](#2-mục-tiêu-dự-án)
3. [Cấu trúc Dự án](#3-cấu-trúc-dự-án)
4. [Yêu cầu Hệ thống](#4-yêu-cầu-hệ-thống)
5. [Cài đặt](#5-cài-đặt)
6. [Cấu hình Dự án](#6-cấu-hình-dự-án)
7. [Cách chạy Dự án](#7-cách-chạy-dự-án)
8. [Lược đồ Cơ sở dữ liệu](#8-lược-đồ-cơ-sở-dữ-liệu)
9. [Giả định và Hạn chế](#9-giả-định-và-hạn-chế)
10. [Xử lý Lỗi](#10-xử-lý-lỗi)
11. [Mở rộng trong tương lai](#11-mở-rộng-trong-tương-lai)

---

## 1. Giới thiệu

Dự án này triển khai một quy trình ETL (Extract, Transform, Load) mạnh mẽ và linh hoạt để thu thập dữ liệu về sách, tác giả và giao dịch bán hàng từ nhiều nguồn khác nhau (API công cộng, tệp CSV) và tải chúng vào một cơ sở dữ liệu SQLite có cấu trúc. Mục tiêu là cung cấp một bộ dữ liệu sạch, chuẩn hóa và làm giàu, sẵn sàng cho các phân tích sâu hơn.

Quy trình được xây dựng theo các best practices về phát triển phần mềm, bao gồm mô-đun hóa bằng Lập trình Hướng đối tượng (OOP), quản lý cấu hình tập trung, xử lý lỗi chi tiết, ghi log chuyên nghiệp, và tối ưu hóa hiệu suất bằng các phép toán vector hóa của Pandas.

## 2. Mục tiêu Dự án

Dự án nhằm đáp ứng các yêu cầu sau:

* **Trích xuất (Extract)**: Tìm nạp thông tin sách và tác giả từ Open Library API (theo thể loại và thông tin nhân khẩu học), cũng như dữ liệu bán hàng từ tệp CSV.
* **Chuyển đổi (Transform)**:
    * Làm sạch và chuẩn hóa dữ liệu từ các nguồn khác nhau.
    * Xử lý các giá trị thiếu, sai định dạng, và ngoại lệ (ví dụ: ngày tháng lịch sử, URL).
    * Kết hợp dữ liệu sách và bán hàng.
    * Tạo các trường dữ liệu dẫn xuất (`total_revenue`, `works_count`, `genre_revenue`).
* **Tải (Load)**: Tải dữ liệu đã xử lý vào một cơ sở dữ liệu SQLite với lược đồ quan hệ được thiết kế chi tiết.
* **Kiểm soát chất lượng**: Đảm bảo tính idempotent, khả năng xử lý lỗi và ghi log đầy đủ.

## 3. Cấu trúc Dự án
Dự án được tổ chức theo cấu trúc module rõ ràng để dễ bảo trì và mở rộng:
```
etl_project/
├── extractors/                 # Các module để trích xuất dữ liệu từ các nguồn khác nhau
│   ├── init.py
│   ├── base_extractor.py       # Lớp cơ sở trừu tượng cho Extractor
│   ├── csv_extractor.py        # Trích xuất dữ liệu từ các tệp CSV
│   ├── api_extractor.py        # Trích xuất dữ liệu từ Open Library APIs (Subjects, Authors)
│   └── database_extractor.py   # (Placeholder) Trích xuất dữ liệu từ cơ sở dữ liệu
├── transformers/               # Các module để chuyển đổi và làm sạch dữ liệu
│   ├── init.py
│   ├── biz_data_preprocessor.py # Làm sạch, xác thực và chuẩn hóa dữ liệu
│   ├── book_sale_merger.py      # Gộp dữ liệu sách và bán hàng
│   ├── data_enricher.py         # Tạo các trường dữ liệu dẫn xuất (derived values)
│   └── etl_transformer.py       # Điều phối các bước Transform
├── loaders/                    # Các module để tải dữ liệu vào các đích đến khác nhau
│   ├── init.py
│   ├── base_loader.py          # Lớp cơ sở trừu tượng cho Loader
│   ├── csv_loader.py           # Tải dữ liệu ra tệp CSV
│   └── db_loader.py            # Tải dữ liệu vào cơ sở dữ liệu SQLite
├── utils/                      # Các hàm tiện ích chung
│   ├── init.py
│   └── logging_config.py       # Cấu hình hệ thống ghi log
├── config_manager.py           # Quản lý tải và truy cập cấu hình
└── etl.py                      # Điểm vào chính của ứng dụng ETL (chứa ETLController)
```

## 4. Yêu cầu Hệ thống

Dự án này yêu cầu:

* Python 3.8+
* Các thư viện Python (sẽ được liệt kê trong `requirements.txt`):
    * `pandas`
    * `requests`
    * `PyYAML` (để đọc file cấu hình YAML)
    * `SQLAlchemy` (để tương tác với SQLite thông qua Pandas `to_sql`)

## 5. Cài đặt

1.  **Clone repository:**
    ```bash
    git clone <URL_repository_của_bạn>
    cd etl_project # hoặc module8/capstone_project nếu đó là thư mục gốc của dự án
    ```
2.  **Tạo và kích hoạt môi trường ảo (khuyến nghị):**
    ```bash
    python -m venv venv
    # Trên Windows:
    .\venv\Scripts\activate
    # Trên macOS/Linux:
    source venv/bin/activate
    ```
3.  **Cài đặt các thư viện cần thiết:**
    ```bash
    pip install -r requirements.txt # Nếu có file requirements.txt
    # Hoặc cài đặt thủ công:
    pip install pandas requests PyYAML SQLAlchemy
    ```

## 6. Cấu hình Dự án

Dự án sử dụng tệp cấu hình `etl_config.yaml` (hoặc `etl_config.json`) để điều chỉnh hành vi mà không cần sửa đổi mã nguồn. Tệp này sẽ được tạo tự động khi bạn chạy `main.py` lần đầu tiên trong môi trường test, hoặc bạn có thể tạo thủ công.

### Các thiết lập cấu hình chính:

* **`logging`**: Cấu hình tên tệp log, thư mục log, và cấp độ log.
* **`extractor`**:
    * `sales_file_path`: Đường dẫn đến tệp CSV chứa dữ liệu bán hàng.
    * `openlibrary_subjects_api_url`, `openlibrary_authors_api_url`: URL gốc của các API Open Library.
    * `api_timeout_seconds`: Thời gian chờ (timeout) cho các cuộc gọi API.
    * `subject_categories`: Danh sách các thể loại sách để trích xuất từ Open Library Subjects API.
    * `api_limit_per_subject`: Giới hạn số lượng bản ghi sách cho mỗi thể loại (để test).
* **`loader`**:
    * `output_csv_path`: Đường dẫn để lưu tệp CSV đầu ra cuối cùng.
    * `load_db_path`: Đường dẫn đến tệp cơ sở dữ liệu SQLite đầu ra (`.db`).
    * `sales_table_name`: Tên bảng chính cho dữ liệu bán hàng trong DB.
* **`pipeline_control`**: Các cờ điều khiển hành vi của pipeline:
    * `api_retries`, `api_retry_delay_seconds`: Cấu hình retry cho các cuộc gọi API.
    * `retry_attempts_load_data`, `delay_load_data`: Cấu hình retry cho việc tải dữ liệu vào DB.
    * `continue_on_missing_customer_file`, `continue_on_missing_order_file`, `continue_on_missing_product_db`: Quyết định có tiếp tục quy trình nếu một số nguồn dữ liệu bị thiếu hay không.

### Ví dụ `etl_config.yaml`:

(Tệp này sẽ được tạo tự động bởi `main.py` khi chạy lần đầu nếu không tồn tại, trong thư mục `etl_data/config/`.)

```yaml
# etl_data/config/etl_config.yaml

logging:
  log_file_name: etl_process.log
  log_dir: <đường_dẫn_đến_thư_mục_log> # Ví dụ: /path/to/your/project/etl_data/logs
  log_level: INFO

extractor:
  sales_file_path: <đường_dẫn_đến_sales_data.csv> # Ví dụ: /path/to/your/project/etl_data/input/sales_data.csv
  openlibrary_subjects_api_url: [https://openlibrary.org/subjects/](https://openlibrary.org/subjects/)
  openlibrary_authors_api_url: [https://openlibrary.org/authors/](https://openlibrary.org/authors/)
  api_timeout_seconds: 15
  subject_categories:
    - architecture
    - art_instruction
    - film
    - music
    - photography
    .....
  api_limit_per_subject: 20 # Giới hạn số lượng sách/thể loại cho mỗi cuộc gọi API

loader:
  output_csv_path: <đường_dẫn_đến_sales_report.csv> # Ví dụ: /path/to/your/project/etl_data/output/sales_report.csv
  load_db_path: <đường_dẫn_đến_sales.db> # Ví dụ: /path/to/your/project/etl_data/output/sales.db
  sales_table_name: sales_data

pipeline_control:
  api_retries: 5
  api_retry_delay_seconds: 5
  retry_attempts_load_data: 3
  delay_load_data: 1
  # Các cờ điều khiển hành vi khi thiếu file nguồn
  continue_on_missing_customer_file: False
  continue_on_missing_order_file: False
  continue_on_missing_product_db: False
```

## 7. Cách chạy Dự án
- Chuẩn bị dữ liệu đầu vào:

Đảm bảo tệp sales_data.csv được đặt trong thư mục được cấu hình bởi extractor.sales_file_path (ví dụ: etl_data/input/sales_data.csv).

Các cuộc gọi API (Open Library) sẽ được thực hiện tự động.

- Chạy script chính:
Mở terminal trong thư mục gốc của dự án (ví dụ: module8/) và chạy lệnh:

```Bash

python etl_project/etl.py
```
**Lưu ý:** Script sẽ tự động tạo cấu trúc thư mục etl_data/config, etl_data/input, etl_data/output, etl_data/logs và tạo tệp cấu hình etl_config.yaml nếu chúng chưa tồn tại. Nó cũng sẽ tạo dữ liệu mẫu (sales_data.csv) để phục vụ việc test.

- Kiểm tra kết quả:

Kiểm tra các tệp log trong thư mục được cấu hình bởi logging.log_dir (ví dụ: etl_data/logs/etl_process.log).

Kiểm tra tệp CSV đầu ra tại loader.output_csv_path (ví dụ: etl_data/output/sales_report.csv).

Kiểm tra tệp cơ sở dữ liệu SQLite tại loader.load_db_path (ví dụ: etl_data/output/sales.db). Bạn có thể sử dụng các công cụ duyệt SQLite (như DB Browser for SQLite) để xem cấu trúc bảng và dữ liệu.

## 8. Lược đồ Cơ sở dữ liệu
Quy trình ETL sẽ tạo ra một cơ sở dữ liệu SQLite với các bảng sau, tuân thủ các mối quan hệ Khóa chính (PK) và Khóa ngoại (FK) đã thiết kế:

Genres: Lưu trữ các thể loại sách duy nhất và tổng doanh thu theo thể loại.

```SQL

CREATE TABLE IF NOT EXISTS Genres (
    genre_id INTEGER PRIMARY KEY AUTOINCREMENT,
    genre_name TEXT NOT NULL UNIQUE,
    total_genre_revenue REAL
);
```
Authors: Lưu trữ thông tin chi tiết về từng tác giả và tổng số sách đã viết.

```SQL

CREATE TABLE IF NOT EXISTS Authors (
    author_key TEXT PRIMARY KEY NOT NULL,
    author_name TEXT,
    personal_name TEXT,
    birth_date TEXT, -- YYYY-MM-DD, năm dạng chuỗi (e.g., '1808', '-384'), hoặc 'Unknown'
    death_date TEXT, -- YYYY-MM-DD, năm dạng chuỗi, hoặc 'Unknown'
    bio TEXT,
    wikipedia_url TEXT,
    fuller_name TEXT,
    works_count INTEGER
);
```
Books: Lưu trữ thông tin cơ bản về từng cuốn sách.

```SQL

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
```
BookAuthors: Bảng liên kết nhiều-nhiều giữa sách và tác giả.

```SQL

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
```
Sales: Lưu trữ dữ liệu giao dịch bán hàng đã được làm giàu thông tin sách.

```SQL

CREATE TABLE IF NOT EXISTS Sales (
    sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_key TEXT NOT NULL,
    date_sold TEXT NOT NULL, -- YYYY-MM-DD hoặc giá trị mặc định '0000-00-00'
    amount_sold INTEGER NOT NULL,
    price REAL NOT NULL,
    title TEXT NOT NULL,
    edition_count INTEGER,
    first_publish_year INTEGER,
    genre_id INTEGER,
    total_revenue REAL,
    FOREIGN KEY (book_key) REFERENCES Books (book_key)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    FOREIGN KEY (genre_id) REFERENCES Genres (genre_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL -- FK này có thể null nếu sách không có genre
);
```

## 9. Giả định và Hạn chế
- Nguồn dữ liệu:

**Open Library API:** Được giả định là có sẵn và có thể truy cập được. Tốc độ truy cập API có thể ảnh hưởng đến thời gian chạy.

**Tệp CSV bán hàng:** Được giả định là có sẵn tại đường dẫn được cấu hình và tuân thủ các cột đầu vào mong đợi.

**Xử lý ngày tháng lịch sử:** Đối với birth_date và death_date của tác giả, dự án cố gắng trích xuất năm (bao gồm cả năm BC) và lưu dưới dạng chuỗi (ví dụ: '1808', '-384', 'Unknown'). Các định dạng không chuẩn có thể không được chuyển đổi thành ngày tháng đầy đủ.

**Giá trị mặc định:** Các giá trị NOT NULL bị thiếu hoặc không hợp lệ sẽ được điền bằng giá trị mặc định (0, 0.0, -1, 'Unknown', '1000-01-01') thay vì dừng quy trình, trừ khi đó là lỗi schema nghiêm trọng.

- Tính Idempotent: Việc tải dữ liệu vào DB được thực hiện bằng cách xóa tất cả dữ liệu cũ trong bảng và chèn dữ liệu mới (DELETE FROM table; INSERT ...) để đảm bảo tính lũy đẳng. Điều này sẽ reset các khóa tự tăng (AUTOINCREMENT) mỗi lần chạy.

- Hiệu suất: Các phép toán Pandas đã được vector hóa để tối ưu hiệu suất, nhưng việc xử lý dữ liệu cực lớn có thể cần các chiến lược phức tạp hơn (ví dụ: chunking, distributed processing).

- Múi giờ: Dữ liệu ngày tháng không xử lý múi giờ; được giả định là naive datetime hoặc UTC nếu không có thông tin cụ thể.

## 10. Xử lý Lỗi
Dự án có cơ chế xử lý lỗi và ghi log mạnh mẽ:

- **try-except toàn diện:** Các khối try-except được sử dụng ở mọi giai đoạn (Extract, Transform, Load) và trong các hàm xử lý dữ liệu chi tiết.

- **Cấp độ log rõ ràng:** Sử dụng DEBUG, INFO, WARNING, ERROR, CRITICAL để phân biệt mức độ nghiêm trọng của vấn đề.

- **Retry Logic:** Các cuộc gọi API và thao tác tải DB có cơ chế thử lại tự động với số lần và độ trễ có thể cấu hình.

- **Validation Report:** Giai đoạn Transform tạo ra báo cáo chất lượng dữ liệu chi tiết, ghi lại các cột bị thiếu, sai kiểu, ngoài phạm vi hoặc sai định dạng.

- **Chiến lược dừng/tiếp tục:** ETLController đưa ra quyết định có dừng toàn bộ pipeline hay tiếp tục (với DataFrame rỗng hoặc giá trị mặc định) tùy thuộc vào loại và mức độ nghiêm trọng của lỗi, cũng như cấu hình dự án.

## 11. Mở rộng trong tương lai
- **Thêm nguồn dữ liệu:** Dễ dàng thêm các loại extractor mới (ví dụ: từ các cơ sở dữ liệu khác, cloud storage) bằng cách kế thừa BaseExtractor.

- **Thêm đích đến:** Dễ dàng thêm các loại loader mới (ví dụ: tải lên Google Cloud Storage, Apache Kafka) bằng cách kế thừa BaseLoader.

- **Tính toán dẫn xuất phức tạp hơn:** Mở rộng DataEnricher để tính toán thêm các chỉ số và phân tích.

- **Triển khai Upsert:** Thay thế logic DELETE FROM và INSERT bằng các chiến lược upsert tinh vi hơn (ví dụ: INSERT ... ON CONFLICT trong PostgreSQL hoặc MERGE trong SQL Server) để tối ưu hiệu suất tải.

- **Phân phối xử lý:** Với dữ liệu rất lớn, có thể tích hợp các framework như Apache Spark hoặc Dask.

- **Quản lý lịch trình:** Sử dụng các công cụ như Apache Airflow để lập lịch và điều phối các chạy ETL.
  