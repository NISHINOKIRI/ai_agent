"""
Конфигурации системы обучения (для будущих улучшений)
"""
from dataclasses import dataclass
from typing import List

@dataclass
class LearningConfig:
    """Настройки самообучения системы"""
    
    # Включение функций обучения
    ENABLE_LEARNING: bool = False
    ENABLE_KNOWLEDGE_EXTRACTION: bool = False
    ENABLE_USER_CORRECTIONS: bool = False
    
    # Пороги и лимиты
    MIN_CONFIDENCE_THRESHOLD: float = 0.3
    MAX_KNOWLEDGE_PER_SESSION: int = 10
    CONFIDENCE_DECAY_DAYS: int = 30
    
    # Настройки извлечения знаний
    KNOWLEDGE_EXTRACTION_ENABLED: bool = False
    AUTO_CORRECTION_PROCESSING: bool = False
    
    # Типы знаний для извлечения
    KNOWLEDGE_TYPES: List[str] = None
    
    def __post_init__(self):
        """Инициализация типов знаний"""
        if self.KNOWLEDGE_TYPES is None:
            self.KNOWLEDGE_TYPES = [
                "fact", "procedure", "configuration", 
                "solution", "best_practice"
            ]

# Глобальный экземпляр конфигурации обучения
learning_config = LearningConfig()