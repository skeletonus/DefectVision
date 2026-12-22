from __future__ import annotations

from ...validator import validator

import numpy as np
import cv2

class mask:
    def __init__(
        self,
        pixels: np.ndarray,
        picture_shape: tuple[int, int] = None
    ):
        if picture_shape is not None:
            validator.validate_shape(picture_shape)

        mask._validate_mask(pixels, picture_shape)
        self.pixels = pixels.astype(np.uint8)

    @staticmethod
    def _validate_mask(
        pixels: np.ndarray,
        picture_shape: tuple[int, int] = None
    ) -> None:
        # Проверка массива маски
        validator.validate_object(pixels, np.ndarray)

        if pixels.ndim != 2:
            raise ValueError(f"Mask must be a 2D array")

        # Проверка значений маски
        mask_values = np.unique(pixels)

        if not 1<= len(mask_values) <=2:
            raise ValueError(f"Mask values must be binary (0 or 1)")

        for value in mask_values:
            validator.validate_int(value, ge=0, le=1)

        if picture_shape is not None:
            if pixels.shape != picture_shape:
                raise ValueError(f"Mask shape {pixels.shape} does not match expected shape {picture_shape}")

    def to_rle(
        self
    ) -> rle:
        """
        Преобразует бинарную маску в RLE (Run-Length Encoding).
        """
        from .rle import rle

        flatten_pixels = self.pixels.flatten(order='F')

        rle_code = []
        count = 0

        for i in range(len(flatten_pixels)):
            if flatten_pixels[i] == 1: # Если пиксель является частью объекта (1)
                if count == 0: # Если это первый пиксель объекта, добавляем его индекс в RLE
                    rle_code.append(i + 1)
                count += 1 
            elif count > 0: # Если пиксель не является частью объекта (0) и мы уже считали пиксели объекта
                rle_code.append(count)
                count = 0

        if count > 0: # Если последний пиксель был частью объекта, добавляем его количество в RLE
            rle_code.append(count)

        return rle(np.array(rle_code, dtype=int))
        
    def to_polygons(
        self,
        epsilon: float = 0.0
    ) -> list[polygon]:
        """
        Преобразует бинарную маску в список полигонов.
        """
        from .polygon import polygon

        # Валидация
        validator.validate_float(epsilon)

        # Логика
        # Находим контуры на бинарной маске
        contours, _ = cv2.findContours(
            self.pixels.astype(np.uint8),
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        ) 
        # Если epsilon > 0, аппроксимируем контуры с помощью алгоритма Дугласа-Пекера
        if epsilon > 0:
            contours = [
                cv2.approxPolyDP(contour, epsilon, closed=True)
                for contour in contours
            ]
        # Возвращаем список полигонов
        return [
            polygon(contour.reshape(-1, 2)) 
            for contour in contours 
            if len(contour) >= 3 and cv2.contourArea(contour) > 0
        ]

    def to_bboxes(
        self,
        area_threshold: int = 0
    ) -> list[bbox]:
        """
        Преобразует бинарную маску в список ограничивающих рамок (bounding boxes).
        """
        from .bbox import bbox

        # Валидация
        validator.validate_int(area_threshold)

        # Логика
        _, _, stats, _ = cv2.connectedComponentsWithStats(self.pixels.astype(np.uint8), connectivity=8)
        bboxes = []

        for x, y, width, height, area in stats[1:]:  # Пропускаем первый компонент (фон)
            x, y, width, height, area = map(float, (x, y, width, height, area))
            if area > area_threshold:
                bboxes.append(bbox((x, y, x + width, y + height)))

        return bboxes

    def rotate90(
        self,
        clockwise: bool = True
    ) -> mask:
        validator.validate_object(clockwise, bool)
        
        return mask(np.rotate90(self.pixels, (-1 if clockwise else 1)))

    def get_shape(self) -> tuple[int, int]:
        return self.pixels.shape