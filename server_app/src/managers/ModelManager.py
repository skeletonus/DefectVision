import time
from dataclasses import dataclass
import asyncio

from models.ModelInterface import ModelInterface
from managers.DatabaseManager import DatabaseManager

@dataclass
class ModelInManager:
    model: ModelInterface
    last_used_time: float
    active_count: int = 0

class ModelManager:
    def __init__(
            self, 
            database_manager: DatabaseManager,
            sleep_time: int = 60 * 5, 
            wait_time: int =60 * 3, 
        ):
        self.sleep_time = sleep_time
        self.wait_time = wait_time

        self.database_manager = database_manager

        self.models = {}

    async def get_model(self, category_id: int) -> ModelInterface:
            """
            Возвращает модель по category_id
            """
            if category_id not in self.models:
                await self._add_model(category_id)
    
            self.models[category_id].active_count += 1
            self.models[category_id].last_used_time = time.time()
                
            return self.models[category_id].model
        
    async def _add_model(self, category_id: int) -> None:
        """
        Добавляет модель в менеджер по category_id
        """
        model_settings = await self.database_manager.get_model_by_category(category_id)
        model = await asyncio.to_thread(self._create_model, model_settings)

        self.models[category_id] = ModelInManager(model=model, last_used_time=time.time())

    def _create_model(self, settings: dict) -> ModelInterface:
            """
            Создает модель по settings из базы данных
            """
            # Проверяем тип модели в словаре и создаем соответствующую модель
            
            raise ValueError(f"Unsupported model format: {settings['model_format']}")

    def set_model_not_active(self, category_id: int) -> None:
        """
        Устанавливает модель неактивной по category_id
        """
        if category_id in self.models:
            self.models[category_id].active_count -= 1
            self.models[category_id].last_used_time = time.time()

    async def _worker(self) -> None:
        """
        Чистит неиспользуемые модели из менеджера
        """
        while True:
            for category_id in list(self.models):
                model = self.models[category_id]

                if (model.last_used_time < time.time() - self.sleep_time) and (model.active_count == 0):
                    del self.models[category_id]

            await asyncio.sleep(self.wait_time)
