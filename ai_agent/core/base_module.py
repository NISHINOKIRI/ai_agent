"""
Базовый класс для всех модулей системы V.L.A.D. GPT
"""
from abc import ABC, abstractmethod
from typing import Any, Dict
import logging

class BaseModule(ABC):
    """Абстрактный базовый класс для модулей"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = self._setup_logger()
        self.initialized = False
        self.module_name = self.__class__.__name__
    
    def _setup_logger(self) -> logging.Logger:
        """Настройка логгера для модуля"""
        logger_name = f"modules.{self.__class__.__name__}"
        logger = logging.getLogger(logger_name)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        
        return logger
    
    @abstractmethod
    def initialize(self) -> bool:
        """Инициализация модуля"""
        pass
    
    @abstractmethod
    def process(self, *args, **kwargs) -> Any:
        """Основной метод обработки"""
        pass
    
    def is_initialized(self) -> bool:
        """Проверка инициализации модуля"""
        return self.initialized
    
    def get_status(self) -> Dict[str, Any]:
        """Получение статуса модуля"""
        return {
            "module_name": self.module_name,
            "initialized": self.initialized,
            "config": self.config
        }
    
    def cleanup(self):
        """Очистка ресурсов модуля"""
        self.initialized = False
        self.logger.info(f"Модуль {self.module_name} очищен")
    
    def health_check(self) -> Dict[str, Any]:
        """Проверка здоровья модуля"""
        return {
            "module": self.module_name,
            "status": "healthy" if self.initialized else "unhealthy",
            "initialized": self.initialized
        }