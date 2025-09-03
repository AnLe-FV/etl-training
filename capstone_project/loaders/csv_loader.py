import os

class CsvLoader:
    """Function to load vào csv for self check purpose"""
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        # get config for member functions
        #self.output_path = self.config.get('loader.output_csv_path','output/output_check.csv') #dòng này sẽ work sai
        self.output_path = self.config.get('loader', {}).get('output_csv_path')
        self.output_dir = self.config.get('loader', {}).get('output_dir')
        #print(f"DEBUG, loading csv to {self.output_path}")
    def put_to_csv_file(self,data,filename:str='some.csv'):
        """
        Lưu DataFrame vào file CSV.
        
        Args:
            data (pandas.DataFrame): Dữ liệu cần lưu
            filename (str): tên file CSV đích
            
        Returns:
            bool: True nếu thành công, False nếu thất bại
        """
        #print(f"DEBUG, loading csv to {self.output_path}")
        # TODO: Đảm bảo thư mục cha tồn tại
        target_file_path = os.path.join(self.output_dir,filename)
        directory = os.path.dirname(target_file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            #return False
        if data.empty:
            self.logger.warning(f"DataFrame trống, không có dữ liệu để tải vào '{self.output_path}'.")
            return False
        try:
            # Lưu DataFrame vào CSV
            data.to_csv(target_file_path, index=False,encoding='utf-8')
            # Trả về true nếu thành công
            self.logger.info(f"Loaded to CSV SUCCESS : {target_file_path}")
            return True
        except Exception as e:
            self.logger.error(f" Error inside creating csv function: {str(e)}")
            return False   
            
    def load_to_csv(self,data):
        """
        Lưu DataFrame vào file CSV.
        
        Args:
            data (pandas.DataFrame): Dữ liệu cần lưu
            output_path (str): Đường dẫn đến file CSV đích
            
        Returns:
            bool: True nếu thành công, False nếu thất bại
        """
        #print(f"DEBUG, loading csv to {self.output_path}")
        # TODO: Đảm bảo thư mục cha tồn tại
        directory = os.path.dirname(self.output_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            #return False
        if data.empty:
            self.logger.warning(f"DataFrame trống, không có dữ liệu để tải vào '{self.output_path}'.")
            return False
        try:
            # Lưu DataFrame vào CSV
            data.to_csv(self.output_path, index=False,encoding='utf-8')
            # Trả về true nếu thành công
            self.logger.info(f"Loaded to CSV SUCCESS : {self.output_path}")
            return True
        except Exception as e:
            self.logger.error(f" Error inside creating csv function: {str(e)}")
            return False    