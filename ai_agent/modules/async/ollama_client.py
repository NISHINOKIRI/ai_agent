"""
Асинхронный клиент для работы с Ollama
"""
import aiohttp
import asyncio
import json
from typing import Dict, Any, List, Optional
from core.base_module import BaseModule
from config.model_config import model_config


class AsyncOllamaClient(BaseModule):
    """Асинхронный клиент для работы с Ollama API"""
    
    def __init__(self, config: Dict[str, Any] = None):
        default_config = {
            'base_url': model_config.OLLAMA_URL.replace('http://', ''),
            'timeout': model_config.TIMEOUT,
            'max_concurrent_requests': 3,
            'retry_attempts': 3,
            'retry_delay': 1.0
        }
        if config:
            default_config.update(config)
        super().__init__(default_config)
        
        self.session: Optional[aiohttp.ClientSession] = None
        self.semaphore: Optional[asyncio.Semaphore] = None
        self.request_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'average_response_time': 0.0
        }
    
    async def initialize(self) -> bool:
        """Асинхронная инициализация клиента"""
        try:
            # Создаем HTTP сессию
            connector = aiohttp.TCPConnector(limit=self.config['max_concurrent_requests'])
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=aiohttp.ClientTimeout(total=self.config['timeout'])
            )
            
            # Семафор для ограничения concurrent запросов
            self.semaphore = asyncio.Semaphore(self.config['max_concurrent_requests'])
            
            # Проверяем подключение
            if await self.health_check():
                self.initialized = True
                self.logger.info("Асинхронный клиент Ollama инициализирован")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Ошибка инициализации асинхронного клиента: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Проверка доступности Ollama"""
        try:
            async with self.session.get(f"http://{self.config['base_url']}/api/tags") as response:
                return response.status == 200
        except Exception as e:
            self.logger.warning(f"Ollama недоступен: {e}")
            return False
    
    async def generate_response(self, prompt: str, model: str = None, 
                              options: Dict[str, Any] = None) -> str:
        """Асинхронная генерация ответа"""
        if not self.initialized or not self.session:
            raise RuntimeError("Клиент не инициализирован")
        
        model = model or model_config.DEFAULT_MODEL
        options = options or model_config.get_generation_options()
        
        data = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": options
        }
        
        async with self.semaphore:
            return await self._make_request_with_retry(data)
    
    async def _make_request_with_retry(self, data: Dict[str, Any]) -> str:
        """Выполнение запроса с повторными попытками"""
        for attempt in range(self.config['retry_attempts']):
            try:
                start_time = asyncio.get_event_loop().time()
                
                async with self.session.post(
                    f"http://{self.config['base_url']}/api/generate",
                    json=data
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        response_time = asyncio.get_event_loop().time() - start_time
                        
                        self.request_stats['total_requests'] += 1
                        self.request_stats['successful_requests'] += 1
                        self._update_avg_response_time(response_time)
                        
                        return result.get("response", "").strip()
                    else:
                        self.logger.warning(f"Ошибка Ollama (код {response.status})")
                        
            except asyncio.TimeoutError:
                self.logger.warning(f"Таймаут запроса (попытка {attempt + 1})")
            except Exception as e:
                self.logger.warning(f"Ошибка запроса (попытка {attempt + 1}): {e}")
            
            if attempt < self.config['retry_attempts'] - 1:
                await asyncio.sleep(self.config['retry_delay'] * (attempt + 1))
        
        self.request_stats['failed_requests'] += 1
        return "Ошибка: не удалось получить ответ от Ollama"
    
    async def batch_generate(self, prompts: List[str], model: str = None,
                           options: Dict[str, Any] = None) -> List[str]:
        """Пакетная генерация ответов"""
        tasks = [
            self.generate_response(prompt, model, options)
            for prompt in prompts
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Обрабатываем исключения
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                self.logger.error(f"Ошибка в пакетном запросе: {result}")
                processed_results.append("Ошибка при генерации ответа")
            else:
                processed_results.append(result)
        
        return processed_results
    
    def _update_avg_response_time(self, new_time: float):
        """Обновление средней времени ответа"""
        total_time = self.request_stats['average_response_time'] * (
            self.request_stats['successful_requests'] - 1
        ) + new_time
        self.request_stats['average_response_time'] = total_time / self.request_stats['successful_requests']
    
    def get_stats(self) -> Dict[str, Any]:
        """Получение статистики запросов"""
        return self.request_stats.copy()
    
    async def cleanup(self):
        """Очистка ресурсов"""
        if self.session:
            await self.session.close()
            self.session = None
        self.initialized = False
        self.logger.info("Асинхронный клиент Ollama очищен")
    
    def process(self, *args, **kwargs) -> Any:
        """Синхронный интерфейс для совместимости"""
        # Для синхронного вызова используем asyncio.run()
        if kwargs.get('batch_mode'):
            return asyncio.run(self.batch_generate(*args, **kwargs))
        else:
            return asyncio.run(self.generate_response(*args, **kwargs))