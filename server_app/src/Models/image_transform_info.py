from dataclasses import dataclass


@dataclass
class image_transform_info:
    """Размеры в порядке (ширина, высота), угол против часовой стрелки."""

    original_size: tuple[int, int]
    rotation: int = 0
    resized_size: tuple[int, int] | None = None
    padding: tuple[int, int, int, int] = (0, 0, 0, 0)
