import json
import numpy as np

class JsonLoader():
    def __init__(self):
        pass
    
    @staticmethod
    def load_ws_json(raw_json: str) -> tuple[str, dict]:
        json_dict = json.loads(raw_json)

        event_type = json_dict.get("type")
        data = json_dict.get("data")

        return event_type, data
    
    @staticmethod
    def load_api_json(raw_json: str):
        json_dict = json.loads(raw_json)

        message_type = json_dict.get("message")
        data = json_dict.get("data")
        
        return message_type, data
    
    @staticmethod
    def load_api_dict(raw_dict: dict):
        
        message_type = raw_dict.get("message")
        data = raw_dict.get("data")

        return message_type, data
    
    @staticmethod
    def dict_to_json(py_dict: dict) -> str:
        py_dict = JsonLoader.convert_ndarray(py_dict)
        raw_json = json.dumps(py_dict, ensure_ascii=False)
        return raw_json
    
    @staticmethod
    def convert_ndarray(x):
        if isinstance(x, np.ndarray):
            return x.tolist()
        elif isinstance(x, dict):
            return {key: JsonLoader.convert_ndarray(value) for key, value in x.items()}
        else:
            return x