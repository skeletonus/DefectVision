from math import floor, ceil

import numpy as np

from .polygon import polygon


class bbox(polygon):
    def __init__(
        self,
        coords: tuple[float, float, float, float]
    ):
        x_min, y_min, x_max, y_max = coords

        x_min = floor(x_min)
        y_min = floor(y_min)
        x_max = ceil(x_max) - 1
        y_max = ceil(y_max) - 1

        super().__init__(
            np.array([
                [x_min, y_min],
                [x_max, y_min],
                [x_max, y_max],
                [x_min, y_max]
            ], dtype=np.int32)
        )