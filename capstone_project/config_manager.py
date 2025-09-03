
import json
import yaml # Cần import yaml ở đây
import os

class ETLConfig:
    def __init__(self, config_path):
        self.config_path = config_path 
        self._config = self._load_config()

    def _load_config(self):
        if not self.config_path:
            raise ValueError("Đường dẫn file cấu hình không được cung cấp.")
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"File cấu hình không tìm thấy: {self.config_path}")

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                if self.config_path.lower().endswith(('.yaml', '.yml')): # Kiểm tra đuôi file
                    return yaml.safe_load(f) 
                elif self.config_path.lower().endswith('.json'):
                    return json.load(f)
                else:
                    raise ValueError(f"Định dạng file cấu hình không được hỗ trợ: {self.config_path}")
        except (json.JSONDecodeError, yaml.YAMLError) as e: # Bắt cả lỗi YAML và JSON
            raise Exception(f"File cấu hình không hợp lệ: {self.config_path}. Lỗi: {e}")
        except Exception as e:
            raise Exception(f"Lỗi không xác định khi đọc file cấu hình: {self.config_path}. Lỗi: {e}")

    def get_config(self):
        return self._config

    def get(self, key_path, default=None):
        keys = key_path.split('.')
        current_level = self._config
        for key in keys:
            if isinstance(current_level, dict) and key in current_level:
                current_level = current_level[key]
            else:
                return default
        return current_level