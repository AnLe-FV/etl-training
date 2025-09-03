import pandas as pd
import re
import numpy as np


def create_authors_dataframe():
    """
    Creates a DataFrame with author data including author_key, author_name, personal_name,
    birth_date, death_date, bio, wikipedia_url, and fuller_name.
    
    Returns:
        pandas.DataFrame: DataFrame with 14 author records
    """
    data = [
        {'author_key': '/authors/OL39732A', 'author_name': 'Solomon Northup', 'personal_name': 'Solomon Northup', 'birth_date': '1808', 'death_date': '1863', 'bio': 'free-born African American kidnapped by slave-traders', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL93286A', 'author_name': 'Joaquim Maria Machado de Assis', 'personal_name': 'Machado de Assis', 'birth_date': '21 June 1839', 'death_date': '29 September 1908', 'bio': 'Machado de Assis was a pioneer Brazilian novelist, poet, playwright and short story writer, widely regarded as the greatest writer of Brazilian literature.\n\n--------\n\nMachado de Assis foi um escritor brasileiro, considerado por muitos críticos, estudiosos, escritores e leitores o maior nome da literatura brasileira. Escreveu em praticamente todos os gêneros literários, sendo poeta, romancista, cronista, dramaturgo, contista, folhetinista, jornalista e crítico literário.', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL2188231A', 'author_name': 'Margaret Hamilton Erdt', 'personal_name': 'Margaret Hamilton Erdt', 'birth_date': '', 'death_date': '', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL2705906A', 'author_name': 'Ernst. ROttger', 'personal_name': '', 'birth_date': '', 'death_date': '', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL135734A', 'author_name': 'Arnold Hauser', 'personal_name': 'Hauser, Arnold', 'birth_date': '1892', 'death_date': '1978', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL8443777A', 'author_name': 'S. Godman', 'personal_name': '', 'birth_date': '', 'death_date': '', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL589629A', 'author_name': 'Harris, Jonathan', 'personal_name': 'Harris, Jonathan', 'birth_date': '', 'death_date': '', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL2625582A', 'author_name': 'Jonathan Harris', 'personal_name': '', 'birth_date': '', 'death_date': '', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL127057A', 'author_name': 'Pliny the Elder', 'personal_name': 'Pliny', 'birth_date': '23 A.D.', 'death_date': '70 A.D.', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL1265214A', 'author_name': 'Kokuritsu Kokkai Toshokan (Japan)', 'personal_name': '', 'birth_date': '', 'death_date': '', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL2832500A', 'author_name': 'Jeff Kinney', 'personal_name': 'Jeff Kinney', 'birth_date': '19 February 1971', 'death_date': 'still alive mate', 'bio': 'Jeffrey Patrick "Jeff" Kinney (born February 19, 1971) is an American game designer and author of children\'s books including the Diary of a Wimpy Kid book series. He is also attributed to be the creator of the children-oriented website Poptropica.\n\nKinney attended Pittsburgh high school in Pittsburgh and currently lives in Tustin, California with his wife and two sons Will and Grant.', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL2787905A', 'author_name': 'Editors of Wallpaper Magazine', 'personal_name': '', 'birth_date': 'August 15, 1929', 'death_date': '', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL197515A', 'author_name': 'Dorothy L. Sayers', 'personal_name': 'Dorothy L. Sayers', 'birth_date': '13 June 1893', 'death_date': '17 December 1957', 'bio': 'An English crime writer, poet, playwright, essayist, translator and Christian humanist.', 'wikipedia_url': '', 'fuller_name': ''},
        {'author_key': '/authors/OL189261A', 'author_name': 'Janet Arnold', 'personal_name': 'Janet Arnold', 'birth_date': '234 BC', 'death_date': '23 B.C.', 'bio': '', 'wikipedia_url': '', 'fuller_name': ''}
    ]
    
    df = pd.DataFrame(data)
    return df

def _sample_converter():
    author_bio_df = pd.DataFrame({
    'author_key': ['OL39732A', 'OL93286A'],
    'author_name': ['Solomon Northup', 'Joaquim Maria Machado de Assis'],
    'birth_date': ['1808', '23 A.D.'],
    'death_date': ['1863', '384 BC']
    })

    # Your code modified
    check_df = author_bio_df[['author_key', 'author_name', 'birth_date', 'death_date']]
    print(check_df)
    parsed_dates = check_df[['author_key', 'author_name']].copy()
    parsed_dates['birth_date'] = pd.to_datetime(check_df['birth_date'], errors='coerce',format='mixed')
    print(parsed_dates)

def parse_historical_dates(df, date_columns):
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
            df[date_col] = df[date_col].apply(parse_date)
            print(f"----------Đã chuẩn hóa cột '{date_col}' của Author Bio. ----------")
            #print(df[['author_key', 'author_name', date_col]])
    
    return df

if __name__ == "__main__":
   
    author_bio_df = create_authors_dataframe()
    check_df = author_bio_df[['author_key', 'author_name','birth_date','death_date']]
    #check_df = parse_historical_dates(check_df,['birth_date', 'death_date'])
    author_bio_df = parse_historical_dates(author_bio_df,['birth_date', 'death_date'])
    print(author_bio_df[['author_key', 'author_name','birth_date','death_date']])

    
    #_sample_converter() 





    







