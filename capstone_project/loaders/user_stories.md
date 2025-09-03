User Story 3.1:
Là một người dùng cuối, tôi muốn có một cơ sở dữ liệu SQLite với lược đồ quan hệ đã được thiết kế, để có thể lưu trữ dữ liệu đã qua xử lý một cách có cấu trúc.
Tiêu chí chấp nhận:
Một lược đồ cơ sở dữ liệu được tạo ra với các bảng: 
 a.Authors, b.Genres, c.Books, d.Sales.
Các mối quan hệ khóa chính (PK) và khóa ngoại (FK) được định nghĩa đúng theo mô hình dữ liệu.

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


--- Sales info sample:
BookId   Date Sold  Amount Sold  Price
OL78871W  2024-07-13            1  51.89
OL1003017W  2023-08-04           16  76.73
OL1001044W  2025-01-27           16  79.95
OL16702878W  2023-09-23           40  34.41
OL518262W  2024-12-01           37  56.34
