import time
from dataclasses import dataclass
import asyncio

from functools import partial

import torch

from .database_manager import database_manager
from ..models.model_interface import model_interface
from ..models.pytorch.pytorch_model import pytorch_model, nchw_to_hwc
from ..models.pytorch.architectures import architectures
from ..models.pipelines.preprocessing import standard_preprocess
from ..models.pipelines.postprocessing import multilabel_segmentation

@dataclass
class model_in_manager:
    model: model_interface
    last_used_time: float
    active_count: int = 0

class model_manager:
    def __init__(
            self, 
            database_manager: database_manager,
            sleep_time: int = 60 * 5, 
            wait_time: int =60 * 3, 
        ):
        self.sleep_time = sleep_time
        self.wait_time = wait_time

        self.database_manager = database_manager

        self.models = {}

    async def get_model(self, category_id: int) -> model_interface:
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

        self.models[category_id] = model_in_manager(model=model, last_used_time=time.time())

    def _create_model(self, settings: dict) -> model_interface:
        """
        Создает модель по параметрам из базы данных.
        """

        meta_parameters = settings["meta_parameters"]

        match settings["model_format"]:
            case "pytorch":
                if not torch.cuda.is_available():
                    raise RuntimeError("CUDA device is unavailable")

                device = torch.device("cuda")

                create_architecture = architectures[settings["architecture"]]

                network = create_architecture(
                    in_channels={"rgb": 3, "l": 1}[settings["channel_type"]],
                    classes=len(settings["class_mapping"]),
                    meta_parameters=meta_parameters
                )

                preprocess_fn = partial(
                    standard_preprocess,
                    target_size=(settings["width"], settings["height"]),
                    channel_type=settings["channel_type"],
                    mean=settings["normalization_mean"],
                    std=settings["normalization_std"]
                )

                match settings["target_type"]:
                    case "rle":
                        output_fn = nchw_to_hwc

                        postprocess_fn = partial(
                            multilabel_segmentation,
                            class_mapping=settings["class_mapping"],
                            threshold=meta_parameters["threshold"]
                        )

                    case "bbox":
                        raise NotImplementedError("BBox detection")

                    case "polygon":
                        raise NotImplementedError("Polygon segmentation")

                    case "cls":
                        raise NotImplementedError("Classification")

                    case _:
                        raise ValueError(
                            f"Unsupported target type: {settings['target_type']}"
                        )

                try:
                    model = pytorch_model(
                        model=network,
                        preprocess_fn=preprocess_fn,
                        output_fn=output_fn,
                        postprocess_fn=postprocess_fn,
                        device=device,
                        defect_names=settings["defect_names"]
                    )

                    model.load_weights(settings["model_path"])

                except torch.cuda.OutOfMemoryError as e:
                    raise RuntimeError("Insufficient GPU memory") from e

                return model

            case _:
                raise ValueError(
                    f"Unsupported model format: {settings['model_format']}"
                )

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
                    del model

            await asyncio.sleep(self.wait_time)
