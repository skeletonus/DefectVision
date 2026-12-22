from __future__ import annotations

from ...validator import validator

import cv2
import numpy as np

class polygon:
    def __init__(
        self, 
        coords: np.ndarray,
        picture_shape: tuple[int, int] = None
    ):
        if picture_shape is not None:
            validator.validate_shape(picture_shape)

        polygon._validate_polygon(coords, picture_shape)
        self.coords = coords.copy()

    @staticmethod
    def _validate_polygon(
        coords: np.ndarray,
        picture_shape: tuple[int, int] = None
    ) -> None:
        """
        Валидирует полигон
        """
        # Проверка массива полигона
        validator.validate_object(coords, np.ndarray)

        if coords.ndim != 2 or coords.shape[1] != 2:
            raise ValueError(f"Polygon must be a 2D array with shape (N, 2): {coords}")

        if len(coords) < 3:
            raise ValueError(f"Polygon must have at least 3 points: {coords}")

        # Проверка координат полигона
        for point in coords:
            validator.validate_int(point[0])
            validator.validate_int(point[1])

        if cv2.contourArea(coords.astype(np.int32)) == 0:
            raise ValueError(f'Polygon must have area greater than 0')

        if picture_shape is not None:
            polygon._validate_polygon_shape(coords, picture_shape)
            
    @staticmethod
    def _validate_polygon_shape(
        coords: np.ndarray,
        picture_shape: tuple[int, int]
    ) -> None:
        height, width = picture_shape
        if np.any(coords[:, 0] >= width) or np.any(coords[:, 1] >= height):
            raise ValueError(f"Polygon coordinates are out of image bounds: {coords}, image shape: {picture_shape}")
        
    def to_bbox(
        self
    ) -> bbox:
        """
        Преобразует полигон в bbox.
        """
        from .bbox import bbox

        x_min = float(np.min(self.coords[:, 0]))
        y_min = float(np.min(self.coords[:, 1]))
        x_max = float(np.max(self.coords[:, 0])) + 1
        y_max = float(np.max(self.coords[:, 1])) + 1

        
        return bbox((x_min, y_min, x_max, y_max))    

    def to_mask(
        self,
        mask_shape: tuple[int, int] = None,
        ex_mask: mask = None
    ) -> mask:
        """
        Преобразует полигон в бинарную маску.
        """
        from .mask import mask

        # Валидация
        if mask_shape is None and ex_mask is None:
            raise ValueError(f'Mask or mask_shape must not be None')

        # Логика  
        mask_pixels = None
        if ex_mask is not None:
            validator.validate_object(ex_mask, mask)
            mask_shape = ex_mask.get_shape()
            mask_pixels = ex_mask.pixels.copy()
        else:
            validator.validate_shape(mask_shape)
            mask_pixels = np.zeros(mask_shape, dtype=np.uint8)

        polygon._validate_polygon_shape(self.coords, mask_shape)

        cv2.fillPoly(mask_pixels, [self.coords.astype(np.int32)], color=1)

        return mask(mask_pixels)

    def rotate90(
        self,
        picture_shape: tuple[int, int],
        clockwise: bool = True
        ) -> polygon:

        validator.validate_shape(picture_shape)
        polygon._validate_polygon_shape(self.coords, picture_shape)
        validator.validate_object(clockwise, bool)

        height, width = picture_shape

        x = self.coords[:, 0]
        y = self.coords[:, 1]

        if clockwise:
            coords = np.column_stack((height - 1 - y, x))
        else:
            coords = np.column_stack((y, width - 1 - x))

        return polygon(coords, (width, height))

    def get_shape(self) -> tuple[int, int]:
        return (
            int(self.coords[:, 1].max()) + 1,
            int(self.coords[:, 0].max()) + 1
        )