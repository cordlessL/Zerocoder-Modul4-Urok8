"""Сервис для управления историей запросов"""
import json
import os
from datetime import datetime
from typing import List, Dict
import config


class HistoryService:
    """Класс для работы с историей запросов"""
    
    def __init__(self):
        self.history_file = config.HISTORY_FILE
        self.max_items = config.MAX_HISTORY_ITEMS
    
    def _load_history(self) -> List[Dict]:
        """Загрузка истории из файла"""
        if not os.path.exists(self.history_file):
            return []
        
        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    
    def _save_history(self, history: List[Dict]):
        """Сохранение истории в файл"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"Ошибка сохранения истории: {e}")
    
    def add_request(self, request_type: str, input_data: str, response: dict):
        """Добавление запроса в историю"""
        history = self._load_history()
        
        new_item = {
            "timestamp": datetime.now().isoformat(),
            "type": request_type,
            "input": input_data[:200] if isinstance(input_data, str) else str(input_data)[:200],
            "response": response
        }
        
        history.insert(0, new_item)
        
        # Ограничиваем количество элементов
        if len(history) > self.max_items:
            history = history[:self.max_items]
        
        self._save_history(history)
    
    def get_history(self) -> List[Dict]:
        """Получение истории запросов"""
        return self._load_history()
