"""Операции над изображениями. Числовые массивы имеют формат HWC."""

import numpy as np
from PIL import Image, ImageOps


def convert_channels(image: Image.Image, channel_type: str) -> Image.Image:
    mode = channel_type.upper()
    if mode not in ("RGB", "L"):
        raise ValueError("Expected rgb or l")
    return image if image.mode == mode else image.convert(mode)


def rotate_image(image: Image.Image, target_size: tuple[int, int]):
    w, h = image.size
    tw, th = target_size
    if (w - h) * (tw - th) < 0:
        return image.transpose(Image.Transpose.ROTATE_90), 90
    return image, 0


def resize_image(image: Image.Image, target_size: tuple[int, int], fill=0):
    """Вписывает изображение в рамку, сохраняя фактические размеры после округления."""
    w, h = image.size
    tw, th = target_size
    if min(w, h, tw, th) <= 0:
        raise ValueError("Dimensions must be positive")
    scale = min(tw / w, th / h)
    size = max(1, round(w * scale)), max(1, round(h * scale))
    if size != image.size:
        image = image.resize(size, Image.Resampling.BILINEAR)
    dx, dy = tw - size[0], th - size[1]
    padding = dx // 2, dy // 2, dx - dx // 2, dy - dy // 2
    if any(padding):
        image = ImageOps.expand(image, border=padding, fill=fill)
    return image, size, padding


def scale_image(image: Image.Image) -> np.ndarray:
    if image.mode not in ("RGB", "L"):
        raise ValueError("Convert to RGB or L before scaling")
    pixels = np.asarray(image, dtype=np.float32) / 255
    return pixels[..., None] if pixels.ndim == 2 else pixels


def normalize_image(image: np.ndarray, mean, std) -> np.ndarray:
    mean = np.asarray(mean, dtype=np.float32)
    std = np.asarray(std, dtype=np.float32)
    if image.ndim != 3 or mean.shape != std.shape or mean.shape != (image.shape[2],):
        raise ValueError("Expected one mean and std per channel")
    if not (np.isfinite(mean).all() and np.isfinite(std).all() and (std > 0).all()):
        raise ValueError(
            "Expected finite means and positive finite standard deviations"
        )
    return (image - mean) / std
