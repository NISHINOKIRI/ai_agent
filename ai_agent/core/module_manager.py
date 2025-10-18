"""
Менеджер для управления модулями системы V.L.A.D. GPT
"""
from typing import Dict, Any, List
import logging
from core.base_module import BaseModule

class ModuleManager:
    """Централизованное управление всеми модулями системы"""
    
    def __init__(self):
        self.modules: Dict[str, BaseModule] = {}
        self.initialized = False
        self.logger = logging.getLogger("core.ModuleManager")
    
    def register_module(self, name: str, module: BaseModule) -> bool:
        """Регистрация модуля в менеджере"""
        if name in self.modules:
            self.logger.warning(f"Модуль {name} уже зарегистрирован")
            return False
        
        self.modules[name] = module
        self.logger.info(f"Модуль {name} зарегистрирован")
        return True
    
    def initialize_all(self) -> bool:
        """Инициализация всех зарегистрированных модулей"""
        success_count = 0
        total_count = len(self.modules)
        
        self.logger.info(f"Начинаю инициализацию {total_count} модулей...")
        
        for name, module in self.modules.items():
            try:
                if module.initialize():
                    success_count += 1
                    self.logger.info(f"✅ Модуль {name} инициализирован успешно")
                else:
                    self.logger.error(f"❌ Ошибка инициализации модуля {name}")
            except Exception as e:
                self.logger.error(f"❌ Исключение при инициализации модуля {name}: {e}")
        
        self.initialized = success_count > 0
        self.logger.info(f"Инициализировано {success_count}/{total_count} модулей")
        return self.initialized
    
    def get_module(self, name: str) -> BaseModule:
        """Получение модуля по имени"""
        return self.modules.get(name)
    
    def get_all_modules_status(self) -> Dict[str, Any]:
        """Получение статуса всех модулей"""
        status = {}
        for name, module in self.modules.items():
            status[name] = module.get_status()
        return status
    
    def get_health_status(self) -> Dict[str, Any]:
        """Получение статуса здоровья всех модулей"""
        health = {}
        for name, module in self.modules.items():
            health[name] = module.health_check()
        return health
    
    def cleanup_all(self):
        """Очистка всех модулей"""
        self.logger.info("Очистка всех модулей...")
        
        for name, module in self.modules.items():
            try:
                module.cleanup()
                self.logger.info(f"Модуль {name} очищен")
            except Exception as e:
                self.logger.error(f"Ошибка очистки модуля {name}: {e}")
        
        self.initialized = False
        self.logger.info("Все модули очищены")

# Глобальный экземпляр менеджера модулей
module_manager = ModuleManager()