import cv2
import numpy as np

from .targets import bbox, polygon, rle, mask
from .visualizer import visualizer


class inference_result:
    def __init__(
        self,
        pixels: np.ndarray,
        response: dict,
        alpha: float = 0.5,
        thickness: int = 2
    ):
        self.pixels = pixels
        self.thickness = thickness

        result = response['result']

        self.target_type = result['target_type']

        self.defect_names = {
            int(class_id): name
            for class_id, name in response['defect_names'].items()
        }

        self.targets = self._parse_targets(result['targets'])
        self.class_ids = sorted(self.targets)
        self.masks = self._prepare_masks()

        self.visualizer = visualizer(
            {
                class_id: self.defect_names[class_id]
                for class_id in self.class_ids
            },
            alpha=alpha
        )

    def _parse_targets(self, targets):
        if self.target_type == 'cls':
            return targets

        target_class = {
            'bbox': bbox,
            'polygon': polygon,
            'rle': rle
        }[self.target_type]

        if self.target_type == 'rle':
            return {
                int(class_id): target_class(target)
                for class_id, target in targets.items()
            }

        return {
            int(class_id): [
                target_class(coords)
                for coords in class_targets
            ]
            for class_id, class_targets in targets.items()
        }

    def _prepare_masks(self) -> dict[int, mask]:
        if self.target_type == 'cls':
            return {}

        shape = self.pixels.shape[:2]
        masks = {}

        for class_id, target in self.targets.items():
            if isinstance(target, rle):
                masks[class_id] = target.to_mask(shape)

            else:
                combined = mask(
                    np.zeros(shape, dtype=np.uint8)
                )

                for poly in target:
                    poly.to_mask(
                        ex_mask=combined,
                        thickness=self.thickness
                    )

                masks[class_id] = combined

        return masks

    def get_masks(self) -> dict[int, mask]:
        return self.masks

    def get_legend(
        self,
        class_ids: list[int] | None = None
    ) -> dict[int, str]:
        return self.visualizer.get_legend(class_ids)

    def visualize(
        self,
        class_ids: list[int] | None = None
    ) -> tuple[bytes, dict[int, str]]:
        if class_ids is None:
            class_ids = self.class_ids

        selected_masks = {
            class_id: self.masks[class_id]
            for class_id in class_ids
            if class_id in self.masks
        }

        result = self.visualizer.visualize(
            self.pixels,
            selected_masks
        )

        result = cv2.cvtColor(
            result,
            cv2.COLOR_RGB2BGR
        )

        _, encoded = cv2.imencode('.png', result)

        return (
            encoded.tobytes(),
            self.get_legend(class_ids)
        )