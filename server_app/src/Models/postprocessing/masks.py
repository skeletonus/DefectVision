"""Бинарные маски HW или HWC в сетке входного изображения."""

import cv2
import numpy as np

from ..image_transform_info import image_transform_info


def threshold_mask(probabilities: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be between 0 and 1")
    return (probabilities >= threshold).astype(np.uint8)


def remove_mask_padding(
    mask: np.ndarray, padding: tuple[int, int, int, int]
) -> np.ndarray:
    left, top, right, bottom = padding
    h, w = mask.shape[:2]
    if min(padding) < 0 or left + right >= w or top + bottom >= h:
        raise ValueError("Invalid padding")
    return mask[top : h - bottom, left : w - right]


def resize_mask(mask: np.ndarray, target_size: tuple[int, int]) -> np.ndarray:
    height, width = mask.shape[:2]
    if (width, height) == target_size:
        return mask

    result = cv2.resize(mask, target_size, interpolation=cv2.INTER_NEAREST)
    if mask.ndim == 3 and result.ndim == 2:
        result = result[..., np.newaxis]
    return result


def rotate_mask(mask: np.ndarray, rotation: int) -> np.ndarray:
    if rotation % 90:
        raise ValueError("Expected a multiple of 90 degrees")
    return np.rot90(mask, k=-(rotation // 90), axes=(0, 1))


def restore_mask(mask: np.ndarray, transform_info: image_transform_info) -> np.ndarray:
    mask = remove_mask_padding(mask, transform_info.padding)
    target_size = transform_info.original_size
    if transform_info.rotation in (90, 270):
        target_size = target_size[::-1]

    mask = resize_mask(mask, target_size)
    return rotate_mask(mask, transform_info.rotation)


def mask_to_rle(mask: np.ndarray) -> list[int]:
    """Пары (начало с единицы, длина) при обходе по столбцам."""
    if mask.ndim != 2:
        raise ValueError("Expected a single HW mask")
    pixels = mask.ravel(order="F") != 0
    runs = np.flatnonzero(np.diff(pixels, prepend=False, append=False)) + 1
    runs[1::2] -= runs[::2]
    return runs.tolist()
