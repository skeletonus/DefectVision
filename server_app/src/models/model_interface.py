from abc import ABC, abstractmethod

from PIL import Image

from .targets import targets_result


class model_interface(ABC):
    @abstractmethod
    def preprocess(self, image: Image.Image):
        """Возвращает входные данные и параметры преобразований этого изображения."""

    @abstractmethod
    def predict(self, inputs):
        """Выполняет предсказание."""

    @abstractmethod
    def postprocess(self, outputs, transform_info) -> targets_result:
        """Формирует разметку в координатах оригинала."""

    def run(self, image: Image.Image) -> targets_result:
        inputs, transform_info = self.preprocess(image)
        outputs = self.predict(inputs)
        return self.postprocess(outputs, transform_info)
