import cv2
import numpy as np

from .targets import mask


class visualizer:
    def __init__(
        self,
        defect_names: dict[int, str],
        alpha: float = 0.5
    ):
        self.defect_names = defect_names
        self.alpha = alpha
        self.colors = self._generate_colors()

    def _generate_colors(self) -> dict[int, tuple[int, int, int]]:
        classes = sorted(self.defect_names)
        colors = {}

        for i, class_id in enumerate(classes):
            hue = int(180 * i / len(classes))

            hsv = np.array(
                [[[hue, 255, 255]]],
                dtype=np.uint8
            )

            rgb = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)[0, 0]

            colors[class_id] = tuple(map(int, rgb))

        return colors

    def _draw_mask(
        self,
        pixels: np.ndarray,
        target: mask,
        color: tuple[int, int, int]
    ):
        selected = target.pixels.astype(bool)

        pixels[selected] = (
            (1 - self.alpha) * pixels[selected]
            + self.alpha * np.asarray(color)
        )

    def visualize(
        self,
        pixels: np.ndarray,
        masks: dict[int, mask]
    ) -> np.ndarray:
        result = pixels.copy()

        for class_id, target in masks.items():
            self._draw_mask(
                result,
                target,
                self.colors[class_id]
            )

        return result

    def get_legend(
        self,
        class_ids: list[int] | None = None
    ) -> dict[int, str]:
        if class_ids is None:
            class_ids = list(self.defect_names)

        legend = {}

        for class_id in class_ids:
            r, g, b = self.colors[class_id]
            color_code = (r << 16) | (g << 8) | b

            legend[color_code] = self.defect_names[class_id]

        return legend