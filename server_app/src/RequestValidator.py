from PIL import Image
import asyncio

from DatabaseManager import DatabaseManager

class RequestValidator:
    MIN_IMAGE_SIZE = 32
    MAX_IMAGE_SIZE = 8192
    MAX_IMAGE_PIXELS = 25_000_000
    
    def __init__(self, database_manager: DatabaseManager):
        self.database_manager = database_manager

    def validate_category_id(self, category_id: int) -> None:
        """
        Валидирует переданный category_id
        """
        if(category_id is None): 
            raise AttributeError("category_id should be initialized")
        
        if isinstance(category_id, bool) or not isinstance(category_id, int):
            raise TypeError("category_id should be int type")

        if(category_id <= 0):
            raise ValueError("category_id should be positive")

    async def validate_category_exists(self, category_id: int) -> None:
        """
        Проверяет, существует ли category_id в базе данных
        """
        if(await self.database_manager.check_category_exists(category_id) is False):
            raise ValueError(f"category_id {category_id} does not exist in the database")

    async def validate_model_by_category_exists(self, category_id: int) -> None:
        """
        Проверяет, существует ли модель для категории
        """
        if(await self.database_manager.check_model_by_category_exists(category_id) is False):
            raise ValueError(f"No model found for category_id {category_id}")

    def validate_image(self, image: Image.Image) -> None:
        """
        Валидирует переданный image
        """
        if(image is None): 
            raise AttributeError("Image should be initialized")
                
        if not isinstance(image, Image.Image):
            raise TypeError("image should be Image type")

        for side in image.size:
            if (not self.MIN_IMAGE_SIZE <= side <= self.MAX_IMAGE_SIZE):
                raise ValueError(f"Image side's size should be between {self.MIN_IMAGE_SIZE} - {self.MAX_IMAGE_SIZE} pixels")

        if(image.width * image.height > self.MAX_IMAGE_PIXELS):
            raise ValueError(f"Image pixels weight should be less than {self.MAX_IMAGE_PIXELS} pixels")

    async def validate_image_content(self, image: Image.Image) -> None:
        """
        Асинхронно валидирует переданный image
        """
        try:
            await asyncio.to_thread(image.load)
        except Exception as e:
            raise ValueError("Image is corrupted or not supported") from e