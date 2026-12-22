from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from math import ceil

from PIL import Image
from matplotlib.figure import Figure
from matplotlib.colors import  to_rgb
from matplotlib.patches import Rectangle
from matplotlib.axes import Axes
from matplotlib.patches import Patch

from ..validator import validator
from .targets.image import image
from .targets.bbox import bbox
from .targets.polygon import polygon
from .targets.rle import rle
from .targets.mask import mask


COLORS = (
    'red',
    'lime',
    'blue',
    'yellow',
    'magenta',
    'cyan',
    'orange',
    'pink',
    'purple',
    'turquoise',
    'gold',
    'coral',
    'violet',
    'brown',
    'white'
)

class dataset_visualizer:

    def __init__(self, classes: list[int]):
        validator.validate_object(classes, list)

        for class_id in classes:
            validator.validate_int(class_id)

        classes = list(set(classes))

        if len(classes) > len(COLORS):
            raise ValueError('Not enough colors for all classes')

        self.class_colors = {
            class_id: to_rgb(color)
            for class_id, color in zip(sorted(classes), COLORS)
        }

    def get_legend(
        self
    ) -> tuple[dict[int, tuple[float, float, float]], Figure]:
        """
        Возвращает соответствие классов дефектов и цветов
        и визуализацию легенды.

        Ключ словаря – идентификатор класса.
        Значение – цвет в формате RGB с компонентами от 0 до 1.
        """

        handles = [
            Patch(color=color, label=f'Class {class_id}')
            for class_id, color in self.class_colors.items()
        ]

        ncol = max(1, min(len(handles), 5))
        nrows = max(1, ceil(len(handles) / ncol))

        fig, ax = plt.subplots(figsize=(ncol * 2, nrows * 0.6))

        if handles:
            ax.legend(
                handles=handles,
                loc='center',
                ncol=ncol,
                frameon=False
            )

        ax.axis('off')
        fig.tight_layout()

        return self.class_colors.copy(), fig

    @staticmethod
    def visualize_image(
        img: image,
        images_dir: Path | str
    ) -> Figure:
        """
        Возвращает визуализацию исходного изображения.
        """
        validator.validate_object(img, image)
        images_dir = validator.validate_dir(images_dir)

        with Image.open(images_dir / img.path) as source:
            pixels = np.array(source.convert('RGB'))

        fig, ax = plt.subplots(figsize=(12, 6))

        ax.imshow(pixels)
        ax.set_title(img.path.name)
        ax.axis('off')

        fig.tight_layout()

        return fig

    def visualize_targets(
        self,
        img: image | None,
        target: dict,
        images_dir: Path | str | None = None,
        picture_shape: tuple[int, int] | None = None
    ) -> Figure:
        """
        Возвращает визуализацию разметки поверх изображенияили чёрного холста.

        Поддерживает BBOX, POLYGON и RLE. CLS не поддерживается
        При img=None необходимо передать picture_shape.
        """

        validator.validate_object(target, dict)

        if img is not None:
            validator.validate_object(img, image)
            images_dir = validator.validate_dir(images_dir)

            with Image.open(images_dir / img.path) as source:
                pixels = np.array(source.convert('RGB'))

            picture_shape = pixels.shape[:2]

        else:
            validator.validate_shape(picture_shape)
            pixels = np.zeros(
                (*picture_shape, 3),
                dtype=np.uint8
            )

        fig, ax = plt.subplots(figsize=(12, 6))
        try:
            ax.imshow(pixels)
            ax.axis('off')

            for class_id, annotations in target.items():

                validator.validate_int(class_id)

                if class_id not in self.class_colors:
                    raise ValueError(f'Color is not defined for class {class_id}')

                color = self.class_colors[class_id]

                if isinstance(annotations, rle):
                    self._draw_rle(ax, annotations, color, picture_shape)

                elif isinstance(annotations, list):

                    if not annotations:
                        raise ValueError('Empty annotations')

                    if isinstance(annotations[0], bbox):
                        self._draw_bboxes(ax, annotations, color, picture_shape)

                    elif isinstance(annotations[0], polygon):
                        self._draw_polygons(ax, annotations, color, picture_shape)

                    else:
                        raise ValueError('Unsupported annotation type')
                elif isinstance(annotations, mask):
                    if annotations.get_shape() != picture_shape:
                        raise ValueError('Mask shape mismatch')

                    self._draw_mask(ax, annotations, color)

                else:
                    raise ValueError('Unsupported annotation type')

            if img is not None:
                ax.set_title(img.path.name)

            fig.tight_layout()

            return fig

        except Exception:
            plt.close(fig)
            raise

    @staticmethod
    def _draw_bboxes(
        ax: Axes,
        annotations: list[bbox],
        color: tuple[float, float, float],
        picture_shape: tuple[int, int]
    ) -> None:

        for annotation in annotations:
            validator.validate_object(annotation, bbox)

            bbox._validate_bbox_shape(
                annotation.coords,
                picture_shape
            )

            x_min, y_min, x_max, y_max = annotation.coords

            rectangle = Rectangle(
                (x_min - 0.5, y_min - 0.5),
                x_max - x_min,
                y_max - y_min,
                edgecolor=color,
                facecolor='none',
                linewidth=2
            )

            ax.add_patch(rectangle)

    @staticmethod
    def _draw_polygons(
        ax: Axes,
        annotations: list[polygon],
        color: tuple[float, float, float],
        picture_shape: tuple[int, int]
    ) -> None:

        pixels = np.zeros(picture_shape, dtype=np.uint8)

        for annotation in annotations:
            validator.validate_object(annotation, polygon)

            annotation_mask = annotation.to_mask(picture_shape)

            pixels |= annotation_mask.pixels

        dataset_visualizer._draw_mask(ax, mask(pixels), color)

    @staticmethod
    def _draw_rle(
        ax: Axes,
        annotation: rle,
        color: tuple[float, float, float],
        picture_shape: tuple[int, int]
    ) -> None:

        validator.validate_object(annotation, rle)

        annotation_mask = annotation.to_mask(picture_shape)

        dataset_visualizer._draw_mask(ax, annotation_mask, color)

    @staticmethod
    def _draw_mask(
        ax: Axes,
        annotation: mask,
        color: tuple[float, float, float]
    ) -> None:
        """
        Накладывает полупрозрачную цветную маску на область построения.
        """

        rgba = np.zeros(
            (*annotation.get_shape(), 4),
            dtype=np.float32
        )

        rgba[:, :, :3] = color
        rgba[:, :, 3] = annotation.pixels * 0.5

        ax.imshow(rgba, interpolation='nearest')