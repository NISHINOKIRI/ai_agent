"""
Модуль пакетной обработки запросов
"""
import asyncio
from typing import List, Dict, Any, Callable
from core.base_module import BaseModule

class AsyncBatchProcessor(BaseModule):
    """Модуль для эффективной пакетной обработки запросов"""
    
    def __init__(self, config: Dict[str, Any] = None):
        default_config = {
            'batch_size': 5,
            'max_concurrent_batches': 2,
            'processing_timeout': 30,
            'enable_progress_tracking': True
        }
        if config:
            default_config.update(config)
        super().__init__(default_config)
        
        self.processing_stats = {
            'total_batches_processed': 0,
            'total_items_processed': 0,
            'avg_batch_processing_time': 0.0,
            'successful_batches': 0,
            'failed_batches': 0
        }
    
    def initialize(self) -> bool:
        """Инициализация модуля"""
        try:
            self.initialized = True
            self.logger.info(f"Модуль пакетной обработки инициализирован с конфигом: {self.config}")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка инициализации процессора: {e}")
            return False
    
    async def process_batch_async(self, items: List[Any], 
                                processor_func: Callable,
                                batch_size: int = None) -> List[Any]:
        """Асинхронная пакетная обработка элементов"""
        if not self.initialized:
            raise RuntimeError("Модуль не инициализирован")
        
        batch_size = batch_size or self.config['batch_size']
        batches = [items[i:i + batch_size] for i in range(0, len(items), batch_size)]
        
        self.logger.info(f"Обработка {len(items)} элементов в {len(batches)} батчах")
        
        semaphore = asyncio.Semaphore(self.config['max_concurrent_batches'])
        
        async def process_single_batch(batch: List[Any], batch_num: int) -> List[Any]:
            async with semaphore:
                try:
                    start_time = asyncio.get_event_loop().time()
                    
                    if asyncio.iscoroutinefunction(processor_func):
                        result = await processor_func(batch)
                    else:
                        # Если функция синхронная, запускаем в thread pool
                        loop = asyncio.get_event_loop()
                        result = await loop.run_in_executor(None, processor_func, batch)
                    
                    processing_time = asyncio.get_event_loop().time() - start_time
                    
                    self.processing_stats['total_batches_processed'] += 1
                    self.processing_stats['successful_batches'] += 1
                    self.processing_stats['total_items_processed'] += len(batch)
                    self._update_avg_processing_time(processing_time)
                    
                    self.logger.debug(f"Батч {batch_num} обработан за {processing_time:.2f}с")
                    return result
                    
                except Exception as e:
                    self.logger.error(f"Ошибка обработки батча {batch_num}: {e}")
                    self.processing_stats['failed_batches'] += 1
                    return [None] * len(batch)  # Возвращаем заглушки для ошибок
        
        # Запускаем все батчи параллельно
        tasks = [
            process_single_batch(batch, i + 1)
            for i, batch in enumerate(batches)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Собираем все результаты в один список
        all_results = []
        for result in results:
            if isinstance(result, Exception):
                self.logger.error(f"Исключение в батче: {result}")
                all_results.extend([None] * batch_size)
            else:
                all_results.extend(result)
        
        return all_results[:len(items)]  # Обрезаем до исходного размера
    
    def _update_avg_processing_time(self, new_time: float):
        """Обновление среднего времени обработки"""
        total_time = self.processing_stats['avg_batch_processing_time'] * (
            self.processing_stats['successful_batches'] - 1
        ) + new_time
        self.processing_stats['avg_batch_processing_time'] = (
            total_time / self.processing_stats['successful_batches']
            if self.processing_stats['successful_batches'] > 0 else 0.0
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Получение статистики обработки"""
        return self.processing_stats.copy()
    
    def process(self, items: List[Any], processor_func: Callable, **kwargs) -> List[Any]:
        """Синхронный интерфейс для совместимости"""
        return asyncio.run(self.process_batch_async(items, processor_func, **kwargs))