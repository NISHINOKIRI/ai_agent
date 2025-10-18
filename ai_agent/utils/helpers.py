"""
Вспомогательные функции для системы V.L.A.D. GPT
"""
import os
import logging
import re
from typing import List, Dict, Any
from config.system_config import system_config

def setup_logging(log_level: str = None, log_file: str = None):
    """Настройка системы логирования"""
    if log_level is None:
        log_level = system_config.LOG_LEVEL
    if log_file is None:
        log_file = system_config.LOG_FILE
    
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    handlers = [logging.StreamHandler()]
    
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(file_handler)
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=handlers
    )
    
    # Уменьшаем verbosity для некоторых библиотек
    logging.getLogger('sentence_transformers').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)

def clean_text(text: str) -> str:
    """Очистка текста с сохранением структуры"""
    if not text:
        return ""
    
    # Убираем лишние пробелы, но сохраняем абзацы
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n', '\n\n', text)
    text = re.sub(r'\n+', '\n', text)
    
    # Убираем специальные символы, которые мешают
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
    
    return text.strip()

def validate_documents(documents: List[Dict]) -> List[Dict]:
    """Валидация документов перед обработкой"""
    valid_docs = []
    
    for doc in documents:
        if not doc.get('content') or not doc.get('source'):
            continue
        
        content = clean_text(doc['content'])
        if len(content) > 50:  # Минимальная длина контента
            doc['content'] = content
            valid_docs.append(doc)
    
    return valid_docs

def get_file_extension(filename: str) -> str:
    """Получение расширения файла в нижнем регистре"""
    return os.path.splitext(filename)[1].lower()

def format_file_size(size_bytes: int) -> str:
    """Форматирование размера файла в читаемом виде"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"

def assess_text_quality(text: str) -> float:
    """Оценка качества извлеченного текста (совместимость с текущим кодом)"""
    if not text:
        return 0.0
    
    # Убираем лишние пробелы для анализа
    clean_text = re.sub(r'\s+', ' ', text.strip())
    
    if len(clean_text) < 10:
        return 0.0
    
    # Критерии качества
    criteria = 0.0
    
    # 1. Доля букв (вместо случайных символов)
    letters_ratio = len(re.findall(r'[а-яА-Яa-zA-Z]', clean_text)) / len(clean_text)
    criteria += letters_ratio * 0.4
    
    # 2. Наличие осмысленных слов
    words = clean_text.split()
    if words:
        meaningful_words = [w for w in words if len(w) > 2 and re.match(r'^[а-яА-Яa-zA-Z]', w)]
        meaningful_ratio = len(meaningful_words) / len(words)
        criteria += meaningful_ratio * 0.4
    
    # 3. Наличие пунктуации (признак структурированного текста)
    punctuation_ratio = len(re.findall(r'[.!?,;:]', clean_text)) / len(clean_text)
    criteria += min(punctuation_ratio * 10, 0.2)  # Нормализуем
    
    return min(criteria, 1.0)

def create_directory_structure():
    """Создание необходимой структуры директорий"""
    directories = [
        system_config.DOCUMENTS_PATH,
        system_config.CACHE_DIR,
        system_config.LOGS_DIR,
        os.path.dirname(system_config.LOG_FILE)
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    print("✅ Структура директорий создана")