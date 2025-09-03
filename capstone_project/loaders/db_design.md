

db_schema = {
            "Genres": """
                CREATE TABLE IF NOT EXISTS Genres (
                    genre_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    genre_name TEXT NOT NULL UNIQUE,
                    total_genre_revenue REAL
                );
            """,
            "Authors": """
                CREATE TABLE IF NOT EXISTS Authors (
                    author_key TEXT PRIMARY KEY NOT NULL,
                    author_name TEXT,
                    personal_name TEXT,
                    birth_date TEXT,
                    death_date TEXT,
                    bio TEXT,
                    wikipedia_url TEXT,
                    fuller_name TEXT,
                    works_count INTEGER
                );
            """,
            "Books": """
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
            """,
            "BookAuthors": """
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
            """,
            "Sales": """
                CREATE TABLE IF NOT EXISTS Sales (
                    sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_key TEXT NOT NULL,
                    date_sold TEXT NOT NULL,
                    amount_sold INTEGER NOT NULL,
                    price REAL NOT NULL,
                    -- Các cột bổ sung từ Books (từ phép gộp trong Transform)
                    title TEXT NOT NULL,
                    edition_count INTEGER,
                    first_publish_year INTEGER,
                    genre_id INTEGER,
                    total_revenue REAL, -- Cột dẫn xuất total_revenue
                    FOREIGN KEY (book_key) REFERENCES Books (book_key)
                        ON UPDATE CASCADE
                        ON DELETE RESTRICT,
                    FOREIGN KEY (genre_id) REFERENCES Genres (genre_id)
                        ON UPDATE CASCADE
                        ON DELETE SET NULL
                );
            """

            


Gemini hình dung lược đồ quan hệ và mối quan hệ giữa các bảng như sau:

Genres (Thể loại):

genre_id (PK) - có thể là một khóa tự tăng hoặc dựa trên subject_name.

genre_name (Unique) - subject_name từ Books Info.

Authors (Tác giả):

author_key (PK) - từ Author Bio Info.

author_name

personal_name

birth_date

death_date

bio

wikipedia_url

fuller_name

Books (Sách):

book_key (PK) - từ Books Info.

title

edition_count

first_publish_year

genre_id (FK tới Genres)

BookAuthors (Bảng liên kết Sách và Tác giả - Many-to-Many):

book_key (PK, FK tới Books)

author_key (PK, FK tới Authors)

(Đây là bảng trung gian để giải quyết mối quan hệ một cuốn sách có nhiều tác giả và một tác giả có nhiều sách).

Sales (Bán hàng):

sale_id (PK - có thể là tự tăng)

book_key (FK tới Books)

date_sold

amount_sold

price