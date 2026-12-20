import numpy as np


class mask:
    def __init__(
        self,
        pixels: np.ndarray
    ):
        self.pixels = pixels

    def get_shape(self) -> tuple[int, int]:
        return self.pixels.shape