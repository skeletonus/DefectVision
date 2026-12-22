from __future__ import annotations

from ...validator import validator

import numpy as np

class rle:
    def __init__(
        self, 
        rle_code: str | np.ndarray,
        picture_shape: tuple[int, int] = None
    ):
        if picture_shape is not None:
            validator.validate_shape(picture_shape)
            
        self.rle_code = rle._validate_rle(rle_code, picture_shape).copy()

    @staticmethod
    def _validate_rle(
        rle_code: str | np.ndarray,
        picture_shape: tuple[int, int] = None
    ) -> np.ndarray:
        validator.validate_object(rle_code, (str, np.ndarray))

        if isinstance(rle_code, str):
            rle_code = np.array(rle_code.split(), dtype=int)

        if rle_code.ndim != 1:
            raise ValueError(f"RLE must be a 1D array")

        if len(rle_code) % 2 != 0:
            raise ValueError(f"RLE must have an even number of elements")

        for value in rle_code:
            validator.validate_int(value, ge=1)

        rle_code = rle_code.astype(np.int64)
        if picture_shape is not None:
            rle._validate_rle_shape(rle_code, picture_shape)

        return rle_code

    @staticmethod
    def _validate_rle_shape(
        rle_code: np.ndarray,
        picture_shape: tuple[int, int]
    ) -> None:
        height, width = picture_shape
        total_pixels = width*height

        if np.any(rle_code[::2] + rle_code[1::2] - 1 > total_pixels):
            raise ValueError("RLE exceeds image boundaries")
        
    def to_mask(
        self, 
        mask_shape: tuple[int, int]
    ) -> mask:
        """
        Преобразует RLE (Run-Length Encoding) в бинарную маску.
        """
        from .mask import mask
        
        # Валидация
        validator.validate_shape(mask_shape)
        rle._validate_rle(self.rle_code, mask_shape)

        # Логика
        starts = self.rle_code[::2] - 1
        lengths = self.rle_code[1::2]

        height, width = mask_shape
        mask_pixels = np.zeros(width * height, dtype=np.uint8)
        
        for start, lenght in zip(starts, lengths):
            mask_pixels[start:start+lenght] = 1

        return mask(mask_pixels.reshape(mask_shape, order='F'))

    def rotate90(
        self,
        picture_shape: tuple[int, int],
        clockwise: bool = True
    ) -> rle:
        validator.validate_shape(picture_shape)
        rle._validate_rle_shape(self.rle_code, picture_shape)
        validator.validate_object(clockwise, bool)

        return self.to_mask(picture_shape).rotate90(clockwise).to_rle()

    def get_min_pixels(self) -> int:
        if self.rle_code.size == 0:
            return 0

        return int(np.max(
            self.rle_code[::2] + self.rle_code[1::2] - 1
        ))