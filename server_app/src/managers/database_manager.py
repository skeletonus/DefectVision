import asyncpg
from typing import Any

import json

class database_manager:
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
        return await self.pool.fetchval(
            """
            SELECT EXISTS(
                SELECT 1
                FROM inference.categories
                WHERE id = $1
            )
            """,
            category_id
        )

    async def check_model_by_category_exists(self, category_id: int) -> bool:
        """
        Проверяет, существует ли модель, связанная с данной категорией category_id в базе данных
        """
        # сделать запрос к базе данных и проверить существование модели на соответствующую категорию
        return await self.pool.fetchval(
                    """
                    SELECT EXISTS(
                        SELECT 1
                        FROM inference.models
                        WHERE category_id = $1 and in_production
                    )
                    """,
                    category_id
                )

    async def get_model_by_category(self, category_id: int) -> dict[str, Any]:
        """
        Получает параметры активной модели по category_id.
        """
        result = await self.pool.fetchrow(
            """
            SELECT
                id AS model_id,
                model_path,
                model_format,
                architecture,
                channel_type,
                target_type,
                (image_size).input_width AS width,
                (image_size).input_height AS height,
                normalization_mean,
                normalization_std,
                meta_parameters,
                class_mapping,
                defect_names,
                version
            FROM inference.active_models
            WHERE category_id = $1
            """,
            category_id
        )

        if result is None:
            raise ValueError(f"No active model for category {category_id}")

        settings = dict(result)

        settings["meta_parameters"] = json.loads(settings["meta_parameters"])

        for key in ("class_mapping", "defect_names"):
            settings[key] = {
                int(k): v
                for k, v in json.loads(settings[key]).items()
            }

        return settings

    async def get_categories_by_parent(
        self,
        parent_category_id: int | None
    ) -> list[dict[str, Any]]:
        """
        Получает дочерние категории по parent_category_id
        """
        result = await self.pool.fetch(
            """
            SELECT
                c.id,
                c.name,
                EXISTS (
                    SELECT 1
                    FROM inference.categories child
                    WHERE child.parent_category_id = c.id
                ) AS has_children,
                EXISTS (
                    SELECT 1
                    FROM inference.active_models m
                    WHERE m.category_id = c.id
                ) AS has_model
            FROM inference.categories c
            WHERE c.parent_category_id IS NOT DISTINCT FROM $1
            ORDER BY c.id
            """,
            parent_category_id
        )

        return [dict(row) for row in result]