import numpy as np
from PIL import Image

from ..image_transform_info import image_transform_info
from ..preprocessing import (
    convert_channels,
    normalize_image,
    resize_image,
    rotate_image,
    scale_image,
)


def standard_preprocess(
    image: Image.Image,
    target_size: tuple[int, int],
    channel_type: str,
    mean=None,
    std=None,
    rotate: bool = True,
    fill=0,
) -> tuple[np.ndarray, image_transform_info]:
    if (mean is None) != (std is None):
        raise ValueError("Pass both mean and std or omit both")
    original_size = image.size
    image = convert_channels(image, channel_type)
    rotation = 0
    if rotate:
        image, rotation = rotate_image(image, target_size)
    image, size, padding = resize_image(image, target_size, fill)
    inputs = scale_image(image)
    if mean is not None:
        inputs = normalize_image(inputs, mean, std)
    return inputs, image_transform_info(original_size, rotation, size, padding)
