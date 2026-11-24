import asyncpg
from typing import Any

class DatabaseManager:
    def __init__(
            self,
            host: str = "localhost",
            port: int = 5432,
            database_name: str = "defect_vision",
            user: str = "postgres",
            password: str = "password",
            min_pool_size: int = 1,
            max_pool_size: int = 5

        ):
        self.host = host
        self.port = port
        self.database_name = database_name
        self.user = user
        self.password = password

        self.min_pool_size = min_pool_size
        self.max_pool_size = max_pool_size

        self.pool = None

    async def connect(self):
        """
        Создает пул соединений с базой данных
        """
        self.pool = await asyncpg.create_pool(
            host=self.host,
            port=self.port,
            database=self.database_name,
            user=self.user,
            password=self.password,
            min_size=self.min_pool_size,
            max_size=self.max_pool_size
        )

    async def disconnect(self):
        """
        Закрывает пул соединений с базой данных
        """
        if self.pool is not None:
            await self.pool.close()
            self.pool = None

    async def check_category_exists(self, category_id: int) -> bool:
        """
        Проверяет, существует ли категория с данным category_id в базе данных
        """
        # сделать запрос к базе данных и проверить существование категории
        pass

    async def check_model_by_category_exists(self, category_id: int) -> bool:
        """
        Проверяет, существует ли модель, связанная с данной категорией category_id в базе данных
        """
        # сделать запрос к базе данных и проверить существование модели на соответствующую категорию
        pass

    async def get_model_by_category(self, category_id: int) -> dict[str, Any]:
        """
        Получает модель по category_id из базы данных
        """
        # сделать запрос к базе данных и получить модель по category_id

        # сформировать словарь с информацией о модели и вернуть его
        pass

    async def get_categories_by_parent(self, parent_category_id: int | None) -> dict[int, str]:
        """
        Получает категории по parent_category_id из базы данных
        """
        # сделать запрос к базе данных и получить категории по parent_category_id

        # сформировать словарь с информацией о категориях и вернуть его
        pass

    async def get_defect_names_by_id(self, defects_id: list[int]) -> dict[int, str]:
        """
        Получает названия дефектов по их id из базы данных
        """
        # сделать запрос

        # сформировать словарь
        pass