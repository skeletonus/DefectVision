from pathlib import Path
from typing import Callable

import numpy as np
import torch
from torch import nn

from ..model_interface import model_interface


def nchw_to_hwc(outputs: torch.Tensor) -> np.ndarray:
    """
    Преобразует тензор формата NCHW в массив NumPy формата HWC
    для одного изображения.
    """
    return outputs[0].permute(1, 2, 0).cpu().numpy()


class pytorch_model(model_interface):
    def __init__(
        self,
        model: nn.Module,
        preprocess_fn: Callable,
        output_fn: Callable,
        postprocess_fn: Callable,
        defect_names: dict[int, str],
        device: str | torch.device = "cpu",
    ):
        self.device = torch.device(device)
        self.model = model.to(self.device)
        self.model.eval()

        self.preprocess_fn = preprocess_fn
        self.output_fn = output_fn
        self.postprocess_fn = postprocess_fn

        self.defect_names = defect_names

    def load_weights(self, path: Path | str):
        weights = torch.load(path, map_location="cpu", weights_only=True)
        self.model.load_state_dict(weights)

    def preprocess(self, image):
        inputs, transform_info = self.preprocess_fn(image)
        # Одно изображение HWC переводим в формат PyTorch NCHW.
        inputs = torch.from_numpy(inputs).permute(2, 0, 1).unsqueeze(0)
        return inputs, transform_info

    def predict(self, inputs: torch.Tensor):
        with torch.inference_mode():
            outputs = self.model(inputs.to(self.device))

        return self.output_fn(outputs)

    def postprocess(self, outputs, transform_info):
        return self.postprocess_fn(outputs, transform_info)
