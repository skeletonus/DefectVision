"""Точки в пикселях (x, y). У боксов координаты границ, у полигонов центры."""

import numpy as np

from ..image_transform_info import image_transform_info


def remove_points_padding(points, padding):
    return np.asarray(points, dtype=np.float64) - padding[:2]


def resize_points(points, source_size, target_size):
    return np.asarray(points, dtype=np.float64) * (
        np.asarray(target_size) / source_size
    )


def rotate_points(points, original_size, rotation):
    """Отменяет поворот в непрерывных координатах границ изображения."""
    x, y = np.asarray(points, dtype=np.float64).T
    w, h = original_size
    if rotation == 90:
        return np.column_stack((w - y, x))
    if rotation == 180:
        return np.column_stack((w - x, h - y))
    if rotation == 270:
        return np.column_stack((y, h - x))
    if rotation == 0:
        return np.column_stack((x, y))
    raise ValueError("Invalid rotation")


def restore_points(
    points, transform_info: image_transform_info, *, pixel_centers=True
) -> np.ndarray:
    """Возвращает вещественные координаты N×2 без обрезки и округления."""
    points = np.asarray(points, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] != 2 or not np.isfinite(points).all():
        raise ValueError("Expected finite (x, y) pairs")
    target_size = transform_info.original_size
    if transform_info.rotation in (90, 270):
        target_size = target_size[::-1]

    # У вершин полигона координаты задают центры пикселей, у бокса — границы.
    offset = 0.5 if pixel_centers else 0.0
    points = remove_points_padding(points + offset, transform_info.padding)
    if transform_info.resized_size is not None:
        points = resize_points(points, transform_info.resized_size, target_size)
    points = rotate_points(
        points, transform_info.original_size, transform_info.rotation
    )
    return points - offset


def bbox_to_points(bbox):
    x0, y0, x1, y1 = bbox
    if x0 >= x1 or y0 >= y1:
        raise ValueError("Expected x_min < x_max and y_min < y_max")
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], dtype=np.float64)


def points_to_bbox(points):
    points = np.asarray(points, dtype=np.float64)
    return tuple(map(float, (*points.min(axis=0), *points.max(axis=0))))


def restore_bbox(
    bbox, transform_info: image_transform_info
) -> tuple[float, float, float, float] | None:
    points = restore_points(bbox_to_points(bbox), transform_info, pixel_centers=False)
    x0, y0, x1, y1 = points_to_bbox(np.clip(points, 0, transform_info.original_size))
    if x0 >= x1 or y0 >= y1:
        return None
    return x0, y0, x1, y1
