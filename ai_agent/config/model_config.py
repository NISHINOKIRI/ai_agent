"""
Конфигурации моделей и AI для V.L.A.D. GPT
"""
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class ModelConfig:
    """Настройки моделей"""
    
    # Ollama настройки
    OLLAMA_URL: str = "http://localhost:11434/api/generate"
    DEFAULT_MODEL: str = "mistral:7b"
    FALLBACK_MODEL: str = "llama3.2:3b"
    
    # Доступные модели
    AVAILABLE_MODELS: List[str] = None
    
    # Настройки генерации
    TEMPERATURE: float = 0.5
    TOP_P: float = 0.9
    NUM_PREDICT: int = 1000
    TIMEOUT: int = 120
    
    # Настройки эмбеддингов
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIM: int = 384
    EMBEDDING_BATCH_SIZE: int = 64
    
    # Настройки поиска
    ENABLE_SEMANTIC_BOOST: bool = True
    ENABLE_QUERY_EXPANSION: bool = True
    MAX_CONTEXT_LENGTH: int = 2500
    
    # НАСТРОЙКИ АСИНХРОННОСТИ (НОВОЕ)
    ENABLE_ASYNC_MODE: bool = True
    ASYNC_BATCH_SIZE: int = 3
    MAX_CONCURRENT_REQUESTS: int = 3
    ASYNC_TIMEOUT: int = 90
    
    def __post_init__(self):
        """Инициализация списка моделей"""
        if self.AVAILABLE_MODELS is None:
            self.AVAILABLE_MODELS = [self.DEFAULT_MODEL, self.FALLBACK_MODEL]
    
    def get_generation_options(self) -> Dict:
        """Получение опций для генерации"""
        return {
            "temperature": self.TEMPERATURE,
            "top_p": self.TOP_P,
            "num_predict": self.NUM_PREDICT
        }
    
    def get_async_config(self) -> Dict:
        """Получение конфигурации для асинхронного режима"""
        return {
            "enable_async": self.ENABLE_ASYNC_MODE,
            "batch_size": self.ASYNC_BATCH_SIZE,
            "max_concurrent_requests": self.MAX_CONCURRENT_REQUESTS,
            "timeout": self.ASYNC_TIMEOUT
        }

# Глобальный экземпляр конфигурации моделей
model_config = ModelConfig()