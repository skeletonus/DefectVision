import cv2
import numpy as np

from .mask import mask


class polygon:
    def __init__(self, coords: np.ndarray):
        self.coords = np.asarray(coords, dtype=np.int32)

    def to_mask(
        self,
        mask_shape: tuple[int, int] = None,
        ex_mask: mask = None,
        thickness: int = 2
    ) -> mask:
        if ex_mask is not None:
            mask_pixels = ex_mask.pixels
        else:
            mask_pixels = np.zeros(mask_shape, dtype=np.uint8)

        cv2.polylines(
            mask_pixels,
            [self.coords],
            isClosed=True,
            color=1,
            thickness=thickness
        )

        return mask(mask_pixels)

    def get_shape(self) -> tuple[int, int]:
        return (
            int(self.coords[:, 1].max()) + 1,
            int(self.coords[:, 0].max()) + 1
        )