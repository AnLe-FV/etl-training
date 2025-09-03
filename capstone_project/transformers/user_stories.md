Phần 2: Chuyển đổi Dữ liệu (Transform)
User Story 2.1:
Là một kỹ sư dữ liệu, tôi muốn làm sạch dữ liệu từ các phản hồi API và tệp CSV, để đảm bảo tính nhất quán và xử lý các giá trị bị thiếu hoặc sai định dạng.

Tiêu chí chấp nhận:
Các trường dữ liệu bị thiếu được xử lý (điền giá trị mặc định hoặc loại bỏ).
Kiểu dữ liệu của các cột trong dữ liệu CSV được chuyển đổi đúng (ví dụ: sale_date sang kiểu ngày, price sang kiểu số thực).

---- Các dữ liệu extract được ----
--- Books info:
            books.append({
                'book_key': book_key,
                'title': title,
                'edition_count': edition_count,
                'first_publish_year': first_publish_year,
                'subject_name': json_data.get('name') # Genre name is here
            })
sample:
book_key,title,edition_count,first_publish_year,subject_name
/works/OL78871W,Twelve years a slave,1029,1853,architecture
/works/OL1003017W,Memórias póstumas de Brás Cubas,147,1881,architecture
/works/OL192381W,Teaching art in the elementary school,4,1954,art instruction
/works/OL8127931W,"Creative Drawing, Point and Line",3,1963,art instruction
/works/OL1331984W,Sozialgeschichte der Kunst und Literatur,128,1951,art history
/works/OL1257866W,Naturalis historia,100,1469,art history


    book_key TEXT PRIMARY KEY NOT NULL,
    title TEXT NOT NULL,
    edition_count INTEGER,
    first_publish_year INTEGER,
    genre_id INTEGER,
    FOREIGN KEY (genre_id) REFERENCES Genres (genre_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL

required: book_key, title, subject_name
edit book_key

--- Book_Author info:
            authors.append({
                        'author_key': author_key,
                        'author_name': author_name,
                        'book_key': book_key # Liên kết tác giả với sách
                    })

sample:
author_key,author_name,book_key
/authors/OL39732A,Solomon Northup,/works/OL78871W
/authors/OL93286A,Joaquim Maria Machado de Assis,/works/OL1003017W
/authors/OL2188231A,Margaret Hamilton Erdt,/works/OL192381W
/authors/OL2705906A,Ernst. ROttger,/works/OL8127931W

required: author_key, author_key
edit author_key


--- Author Bio info:
            author_info['author_key'] = json_data.get('key')
            author_info['author_name'] = json_data.get('name')
            author_info['personal_name'] = json_data.get('personal_name')
            author_info['birth_date'] = json_data.get('birth_date')
            author_info['death_date'] = json_data.get('death_date')
            # Lấy thông tin bio nếu có, có thể là string hoặc dict
            bio = json_data.get('bio')
            if isinstance(bio, dict) and 'value' in bio:
                author_info['bio'] = bio['value']
            elif isinstance(bio, str):
                author_info['bio'] = bio
            else:
                author_info['bio'] = None
            
            author_info['wikipedia_url'] = json_data.get('wikipedia')
            author_info['fuller_name'] = json_data.get('fuller_name')

sample:
 author_key                     author_name           personal_name  ...                                                bio wikipedia_url fuller_name
/authors/OL39732A                 Solomon Northup         Solomon Northup  ...  free-born African American kidnapped by slave-...          None        None
/authors/OL93286A  Joaquim Maria Machado de Assis        Machado de Assis  ...  Machado de Assis was a pioneer Brazilian novel...          None        None
/authors/OL2188231A          Margaret Hamilton Erdt  Margaret Hamilton Erdt  ...                                               None          None        None
/authors/OL2705906A                  Ernst. ROttger                    None  ...                                               None          None        None
/authors/OL135734A                   Arnold Hauser          Hauser, Arnold  ...                                               None          None        None

nullable: bio, death_date, wikipedia_url, fuller_name, birth_date
require author_key
edit author_key

    author_key TEXT PRIMARY KEY NOT NULL,
    author_name TEXT,
    personal_name TEXT,
    birth_date TEXT, -- Lưu dưới dạng 'YYYY-MM-DD' hoặc 'YYYY-MM-DD HH:MM:SS'
    death_date TEXT, -- Lưu dưới dạng 'YYYY-MM-DD' hoặc 'YYYY-MM-DD HH:MM:SS'
    bio TEXT,
    wikipedia_url TEXT,
    fuller_name TEXT,
    works_count INTEGER






--- Sales info sample:
BookId   Date Sold  Amount Sold  Price
OL78871W  2024-07-13            1  51.89
OL1003017W  2023-08-04           16  76.73
OL1001044W  2025-01-27           16  79.95
OL16702878W  2023-09-23           40  34.41
OL518262W  2024-12-01           37  56.34

sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_key TEXT NOT NULL,
    date_sold TEXT NOT NULL,
    amount_sold INTEGER NOT NULL,
    price REAL NOT NULL,

required all: book_key


Các vấn đề: 
.Có nên validate trước khi clean up data không?
.Nếu validate mà fail (thiếu trường required, lỗi khi chuyển đổi data type) thì có nên abort ? hay là loại bỏ record lỗi và xử lý tiếp các record không lỗi?
. Có bao nhiêu đối tượng data cần check thì có bấy nhiêu hàm validate?


nên có các phương thức riêng biệt cho từng DataFrame chính mà bạn sẽ xử lý, và trong mỗi phương thức đó, kết hợp cả validation và cleaning.

Ví dụ:

_clean_and_validate_books(self, books_df) -> pd.DataFrame

_clean_and_validate_authors(self, authors_df, author_demographics_df) -> pd.DataFrame

_clean_and_validate_sales(self, sales_df) -> pd.DataFrame

_create_genres_df(self, books_df) -> pd.DataFrame (Tạo bảng Genres từ subject_name)

_create_book_authors_df(self, book_author_df) -> pd.DataFrame


User Story 2.2:
Là một kỹ sư dữ liệu, tôi muốn kết hợp dữ liệu sách từ API với dữ liệu bán hàng từ CSV, để liên kết thông tin chi tiết của sách với các giao dịch bán hàng.
Tiêu chí chấp nhận:
Hai tập dữ liệu được join với nhau dựa trên một khóa chung (ví dụ: book_id).
Dữ liệu sau khi kết hợp chứa cả thông tin sách và thông tin bán hàng.



User Story 2.3:
Là một kỹ sư dữ liệu, tôi muốn tạo ra các trường dữ liệu dẫn xuất, để phục vụ cho các phân tích sâu hơn.
Tiêu chí chấp nhận:
Một cột total_revenue mới được tạo ra bằng cách nhân quantity_sold với price_per_unit.
Các trường dẫn xuất khác (nếu có) được tính toán chính xác.
User Story 2.4:
Là một kỹ sư dữ liệu, tôi muốn tổng hợp dữ liệu, để tính toán các chỉ số quan trọng như tổng doanh thu theo thể loại hoặc số sách của mỗi tác giả.
Tiêu chí chấp nhận:
Tạo ra được một bảng tổng hợp hiển thị tổng doanh số cho mỗi thể loại.
Tạo ra được một bảng tổng hợp hiển thị số lượng sách được viết bởi mỗi tác giả.
