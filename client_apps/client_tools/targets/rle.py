import numpy as np

from .mask import mask


class rle:
    def __init__(
        self,
        rle_code: np.ndarray
    ):
        self.rle_code = np.asarray(rle_code, dtype=np.int64)

    def to_mask(
        self,
        mask_shape: tuple[int, int]
    ) -> mask:
        starts = self.rle_code[::2] - 1
        lengths = self.rle_code[1::2]

        height, width = mask_shape

        mask_pixels = np.zeros(
            width * height,
            dtype=np.uint8
        )

        for start, length in zip(starts, lengths):
            mask_pixels[start:start + length] = 1

        return mask(
            mask_pixels.reshape(mask_shape, order='F')
        )