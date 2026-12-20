from PIL import Image, UnidentifiedImageError
from io import BytesIO
from fastapi import UploadFile

import asyncio

from ..managers.database_manager import database_manager


class request_validator:
    def __init__(
            self, 
            database_manager: database_manager,
            max_image_size: int = 5 * 1024 * 1024,
            min_image_side: int = 32,
            max_image_side: int = 8192,
            max_image_pixels: int = 25000000
        ):
        self.max_image_size = max_image_size
        self.min_image_side = min_image_side
        self.max_image_side = max_image_side
        self.max_image_pixels = max_image_pixels
        
        self.database_manager = database_manager

    async def validate_category_exists(self, category_id: int) -> None:
        """
        Проверяет существование категории в БД
        """
        if(await self.database_manager.check_category_exists(category_id) is False):
            raise ValueError(f"category_id {category_id} does not exist in the database")

    async def validate_model_by_category_exists(self, category_id: int) -> None:
        """
        Проверяет, существует ли модель по категории в БД
        """
        if(await self.database_manager.check_model_by_category_exists(category_id) is False):
            raise ValueError(f"No model found for category_id {category_id}")

    async def validate_perform_image(self, image: UploadFile) -> Image.Image:
        """
        Валидирует переданный image
        """
        # проверяем UploadFile
        if image.content_type not in ("image/jpeg", "image/png", "image/mpo"):
            raise ValueError("Unsupported image type")

        if image.size is None:
            raise ValueError("Invalid image size")
        
        if image.size > self.max_image_size:
            raise ValueError(f"Image size larger than {self.max_image_size} bytes")

        # Читаем файл и проверяем его
        try:
            # Читаем не выше лимита. +1, чтобы поймать превышение объема
            image_bytes = await image.read(self.max_image_size + 1)
        except OSError as e:
            raise ValueError("Failed to read uploaded image") from e

        if not image_bytes:
            raise ValueError("Image is empty")

        if len(image_bytes) > self.max_image_size:
            raise ValueError(f"Image size larger than {self.max_image_size} bytes")

        # Преобразуем в Image и проверяем его
        try:
            with Image.open(BytesIO(image_bytes)) as img:
                if img.format not in ('PNG', 'JPEG', 'MPO'):
                    raise ValueError(f"Unsupported image type: {img.format}")

                for side in img.size:
                    if (not self.min_image_side <= side <= self.max_image_side):
                        raise ValueError(f"Image side's size should be between {self.min_image_side} - {self.max_image_side} pixels")

                if(img.width * img.height > self.max_image_pixels):
                    raise ValueError(f"Image pixels weight should be less than {self.max_image_pixels} pixels")

                return await asyncio.to_thread(img.convert, "RGB")
            
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
            raise ValueError("Invalid image") from e
        