from __future__ import annotations

from ...validator import validator

import numpy as np
from math import floor, ceil

class bbox:
    def __init__(
        self, 
        coords: tuple[float, float, float, float],
        picture_shape: tuple[int, int] = None
    ):
        if picture_shape is not None:
            validator.validate_shape(picture_shape)

        bbox._validate_bbox(coords, picture_shape)
        self.coords = coords

    @staticmethod
    def _validate_bbox(
        coords: tuple[float, float, float, float],
        picture_shape: tuple[int, int] = None
    ) ->  None:
        validator.validate_object(coords, tuple)

        if len(coords) != 4:
            raise ValueError(f"Bounding box must have 4 elements: {coords}")

        for coord in coords:
            validator.validate_float(coord)

        x_min, y_min, x_max, y_max = coords

        if not (x_min < x_max and y_min < y_max):
            raise ValueError(f"Invalid bounding box coordinates: {coords}")

        if picture_shape is not None:
            bbox._validate_bbox_shape(coords, picture_shape)
        
    @staticmethod
    def _validate_bbox_shape(
        coords: tuple[float, float, float, float],
        picture_shape: tuple[int, int]
    ) -> None:
        x_min, y_min, x_max, y_max = coords
        height, width = picture_shape
        if not (x_min < width and x_max <= width and y_min < height and y_max <= height):
            raise ValueError(f"Bounding box coordinates are out of image bounds: {coords}, image shape: {picture_shape}")
    
    def to_mask(
        self,
        mask_shape: tuple[int, int] = None,
        ex_mask: mask = None,
    ) -> mask:
        """
        Преобразует bbox в бинарную маску.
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

        bbox._validate_bbox_shape(self.coords, mask_shape)

        x_min, y_min, x_max, y_max = self.coords
        mask_pixels[floor(y_min):ceil(y_max), floor(x_min):ceil(x_max)] = 1

        return mask(mask_pixels)

    def to_polygon(
        self
    ) -> polygon:
        """
        Преобразует bbox в полигон.
        """
        from .polygon import polygon

        x_min, y_min, x_max, y_max = self.coords
        x_min, y_min = floor(x_min), floor(y_min)
        x_max, y_max = ceil(x_max), ceil(y_max)

        polygon_coords = np.array([
            [x_min, y_min],
            [x_max-1, y_min],
            [x_max-1, y_max-1],
            [x_min, y_max-1]
        ], dtype=np.int32)

        return polygon(polygon_coords)

    @staticmethod
    def to_xyxy(
        coords: tuple[float, float, float, float],
        from_form: str
    ) -> bbox:
        """
        Преобразует формат bbox к основному формату(xyxy)
        """
        formats = ["xyxy", "xywh", "cxcywh"]
        # Валидация
        validator.validate_object(coords, tuple)
        for coord in coords:
            validator.validate_float(coord)

        from_form = validator.validate_str(from_form, formats)

        # Логика
        if from_form == "xywh":
            x, y, w, h = coords
            coords = (x, y, x + w, y + h)
        elif from_form == "cxcywh":
            cx, cy, w, h = coords
            coords = ((cx - w / 2), (cy - h / 2), (cx + w / 2), (cy + h / 2))

        return bbox(coords)

    def to_format(
        self,
        to_form: str
    ) -> tuple[float, float, float, float]:
        """
        Преобразует bbox из основного формата в к другим
        """
        formats = ["xyxy", "xywh", "cxcywh"]
        # Валидация
        to_form = validator.validate_str(to_form, formats)
        # Логика
        x_min, y_min, x_max, y_max = self.coords
        if to_form == "xyxy":
            return self.coords
        elif to_form == "xywh":
            return (x_min, y_min, x_max - x_min, y_max - y_min)
        elif to_form == "cxcywh":
            return (((x_min + x_max) / 2), ((y_min + y_max) / 2), x_max - x_min, y_max - y_min)

    def rotate90(
        self,
        picture_shape: tuple[int, int],
        clockwise: bool = True
    ) -> bbox:
        validator.validate_shape(picture_shape)
        bbox._validate_bbox_shape(self.coords, picture_shape)
        validator.validate_object(clockwise, bool)

        height, width = picture_shape
        x_min, y_min, x_max, y_max = self.coords

        coords = None
        if clockwise:
            coords = (
                height - y_max,
                x_min,
                height - y_min,
                x_max
            )
        else:
            coords = (
                y_min,
                width - x_max,
                y_max,
                width - x_min
            )

        return bbox(coords, (width, height))

    def get_shape(self) -> tuple[int, int]:
        return ceil(self.coords[3]), ceil(self.coords[2])