from PIL import Image
from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

class Defect(BaseModel):
    defect_id: int
    confidence: float = Field(ge=0, le=1)
    bbox: tuple[int, int, int, int]

class ModelInterface(ABC):
    def __init__(
            self,
            model_id: int, 
            model_format: str,
            model,
            width: int,
            height: int,
            meta_parameters: dict = None
        ):
        self.model_id = model_id
        self.model = model
        self.width = width
        self.height = height
        self.model_format = model_format
        self.meta_parameters = meta_parameters

    @abstractmethod
    def preprocess(self, image: Image.Image):
        """
        Предобрабатывает изображение перед инференсом модели
        """
        pass

    @abstractmethod
    def predict(self, preaprocessed_image):
        """
        Выполняет инференс модели на изображении
        """

    @abstractmethod
    def postprocess(self, output: list) -> list[Defect]:
        """
        Постобрабатывает результат инференса модели
        """
        pass

    def run(self, image: Image.Image) -> list[Defect]:
        """
        Выполняет пердобработку, предсказание и постобработку изображения
        """
        preprocessed_image = self.preprocess(image)
        output = self.predict(preprocessed_image)
        defects = self.postprocess(output)

        return defects
