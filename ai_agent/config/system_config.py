"""
Системные конфигурации для V.L.A.D. GPT
"""
import os
from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class SystemConfig:
    """Основные системные настройки"""
    
    # Пути
    BASE_DIR: str = "C:/ai_agent"
    DOCUMENTS_PATH: str = "C:/ai_agent/documents/"
    CACHE_DIR: str = "C:/ai_agent/cache/"
    KNOWLEDGE_DB_PATH: str = "C:/ai_agent/knowledge.db"
    LOGS_DIR: str = "C:/ai_agent/logs/"
    
    # Настройки производительности
    ENABLE_CACHING: bool = True
    ENABLE_ASYNC: bool = False
    BATCH_SIZE: int = 64
    MAX_CONCURRENT_REQUESTS: int = 3
    
    # Настройки чанкования
    CHUNK_SIZE: int = 150
    CHUNK_OVERLAP: int = 30
    MIN_CHUNK_LENGTH: int = 20
    
    # Настройки поиска
    SEARCH_TOP_K: int = 8
    MIN_SIMILARITY_SCORE: float = 0.1
    ENABLE_QUERY_EXPANSION: bool = True
    
    # Настройки логирования
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "C:/ai_agent/logs/system.log"
    
    def __post_init__(self):
        """Создание необходимых директорий"""
        os.makedirs(self.DOCUMENTS_PATH, exist_ok=True)
        os.makedirs(self.CACHE_DIR, exist_ok=True)
        os.makedirs(self.LOGS_DIR, exist_ok=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Конвертация в словарь"""
        return {
            'base_dir': self.BASE_DIR,
            'documents_path': self.DOCUMENTS_PATH,
            'cache_dir': self.CACHE_DIR,
            'enable_caching': self.ENABLE_CACHING,
            'chunk_size': self.CHUNK_SIZE,
            'chunk_overlap': self.CHUNK_OVERLAP,
            'search_top_k': self.SEARCH_TOP_K
        }

# Глобальный экземпляр конфигурации
system_config = SystemConfig()