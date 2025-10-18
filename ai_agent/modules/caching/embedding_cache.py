"""
Модуль кэширования эмбеддингов для V.L.A.D. GPT
"""
import os
import pickle
import hashlib
from typing import List, Dict, Optional, Any
from core.base_module import BaseModule
from config.system_config import system_config

class EmbeddingCache(BaseModule):
    """Модуль для кэширования и загрузки эмбеддингов"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.cache_dir = system_config.CACHE_DIR
        self.enabled = system_config.ENABLE_CACHING
        self.cache_hits = 0
        self.cache_misses = 0
    
    def initialize(self) -> bool:
        """Инициализация модуля кэширования"""
        try:
            if not self.enabled:
                self.logger.info("Кэширование отключено в конфигурации")
                self.initialized = True
                return True
            
            os.makedirs(self.cache_dir, exist_ok=True)
            self.initialized = True
            self.logger.info("Модуль кэширования эмбеддингов инициализирован")
            return True
            
        except Exception as e:
            self.logger.error(f"Ошибка инициализации кэширования: {e}")
            return False
    
    def get_cache_key(self, chunks: List[Dict]) -> str:
        """Генерация ключа кэша на основе содержимого чанков"""
        content_str = "".join(
            f"{chunk['source']}:{chunk['content'][:100]}" 
            for chunk in sorted(chunks, key=lambda x: x['source'])
        )
        return hashlib.md5(content_str.encode()).hexdigest()
    
    def load_embeddings_from_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Загрузка эмбеддингов из кэша"""
        if not self.enabled or not self.initialized:
            return None
            
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.pkl")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                    self.cache_hits += 1
                    self.logger.info(f"Загружены эмбеддинги из кэша: {cache_key}")
                    return cached_data
            except Exception as e:
                self.logger.error(f"Ошибка загрузки из кэша {cache_key}: {e}")
        
        self.cache_misses += 1
        return None
    
    def save_embeddings_to_cache(self, cache_key: str, embeddings: Any, chunks: List[Dict]):
        """Сохранение эмбеддингов в кэш"""
        if not self.enabled or not self.initialized:
            return
            
        try:
            cache_file = os.path.join(self.cache_dir, f"{cache_key}.pkl")
            cache_data = {
                'embeddings': embeddings,
                'chunks': chunks,
                'cache_key': cache_key,
                'chunk_count': len(chunks),
                'timestamp': os.path.getmtime(cache_file) if os.path.exists(cache_file) else None
            }
            
            with open(cache_file, 'wb') as f:
                pickle.dump(cache_data, f)
                
            self.logger.info(f"Сохранены эмбеддинги в кэш: {cache_key} ({len(chunks)} чанков)")
        except Exception as e:
            self.logger.error(f"Ошибка сохранения в кэш {cache_key}: {e}")
    
    def clear_cache(self) -> bool:
        """Очистка кэша"""
        try:
            cache_files = [f for f in os.listdir(self.cache_dir) if f.endswith('.pkl')]
            for file in cache_files:
                os.remove(os.path.join(self.cache_dir, file))
                
            self.cache_hits = 0
            self.cache_misses = 0
            self.logger.info(f"Кэш очищен: удалено {len(cache_files)} файлов")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка очистки кэша: {e}")
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Получение статистики кэша"""
        if not os.path.exists(self.cache_dir):
            return {
                "enabled": self.enabled,
                "cache_files": 0,
                "total_size": 0,
                "hit_rate": 0.0,
                "hits": self.cache_hits,
                "misses": self.cache_misses
            }
        
        cache_files = [f for f in os.listdir(self.cache_dir) if f.endswith('.pkl')]
        total_size = sum(os.path.getsize(os.path.join(self.cache_dir, f)) for f in cache_files)
        
        total_requests = self.cache_hits + self.cache_misses
        hit_rate = self.cache_hits / total_requests if total_requests > 0 else 0.0
        
        return {
            "enabled": self.enabled,
            "cache_files": len(cache_files),
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "hit_rate": round(hit_rate, 3),
            "hits": self.cache_hits,
            "misses": self.cache_misses
        }
    
    def process(self, chunks: List[Dict], embeddings: Any = None) -> Any:
        """
        Основной метод обработки:
        - Если embeddings=None: пытается загрузить из кэша
        - Если embeddings передан: сохраняет в кэш
        """
        if embeddings is None:
            # Режим загрузки
            cache_key = self.get_cache_key(chunks)
            cached_data = self.load_embeddings_from_cache(cache_key)
            if cached_data:
                return cached_data
            return None
        else:
            # Режим сохранения
            cache_key = self.get_cache_key(chunks)
            self.save_embeddings_to_cache(cache_key, embeddings, chunks)
            return None
    
    def health_check(self) -> Dict[str, Any]:
        """Проверка здоровья модуля кэширования"""
        base_health = super().health_check()
        cache_stats = self.get_cache_stats()
        
        base_health.update({
            "cache_enabled": self.enabled,
            "cache_files": cache_stats["cache_files"],
            "hit_rate": cache_stats["hit_rate"],
            "writable": os.access(self.cache_dir, os.W_OK) if os.path.exists(self.cache_dir) else False
        })
        
        return base_health