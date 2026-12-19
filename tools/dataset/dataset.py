from .targets.bbox import bbox
from .targets.mask import mask
from .targets.rle import rle
from .targets.polygon import polygon
from .targets.image import image

from pathlib import Path
import pandas as pd
import numpy as np
from PIL import Image, UnidentifiedImageError
from PIL.Image import DecompressionBombError

from ..validator import validator

CLASSIFICATION = "classification"
DETECTION = "detection"
SEGMENTATION = "segmentation"

CLS = 'cls'
BBOX = 'bbox'
RLE = 'rle'
POLYGON = 'polygon'
MASK = 'mask'

IMAGE_FORMATS = ['.png', '.jpeg', '.jpg']

class dataset:
    def __init__(
            self,
            task: str,
            target_type: str,
            images_dir_path: Path | str,
            targets: pd.DataFrame
        ):

        self.task = validator.validate_str(task, [CLASSIFICATION, DETECTION, SEGMENTATION])

        task_targets = {
            CLASSIFICATION: [CLS],
            DETECTION: [BBOX],
            SEGMENTATION: [RLE, POLYGON]
        }
        self.target_type = validator.validate_str(target_type, task_targets[self.task])

        self.images_dir = self._validate_images_dir(images_dir_path)

        self._validate_targets_content(targets)
        self.targets_df = targets
    
    def _validate_images_dir(self, images_dir_path: str | Path) -> Path:
        images_dir_path = validator.validate_dir(images_dir_path)

        for file in images_dir_path.iterdir():
            validator.validate_file(file, valid_formats=IMAGE_FORMATS)

        return images_dir_path
        
    def _validate_targets_content(self, targets: pd.DataFrame) -> None:
        validator.validate_object(targets, pd.DataFrame)

        # Валидация колонок
        targets_col_set = set(targets.columns)
        expected_col_set = set(['image', 'targets'])

        if not targets.columns.is_unique:
            raise ValueError(f'Not unique columns founded in targets: {targets.columns}')

        unexpected = targets_col_set-expected_col_set
        if unexpected:
            raise ValueError(f'Unexpected columns in targets dataframe: {unexpected}. Expected: {expected_col_set}')

        not_found = expected_col_set - targets_col_set
        if not_found:
            raise ValueError(f'No required columns in targets dataframe: {not_found}. Expected: {expected_col_set}')

        if targets.empty:
            raise ValueError(f'Targets dataframe is empty')
    
        target_validators = {
            CLS: self._validate_cls_targets,
            BBOX: self._validate_bbox_targets,
            RLE: self._validate_rle_targets,
            POLYGON: self._validate_polygon_targets
        }

        validate_target = target_validators[self.target_type]

        image_paths = set()

        for img, target in targets[['image', 'targets']].itertuples(
            index=False, name=None
        ):
            validator.validate_object(img, image)

            if img.path in image_paths:
                raise ValueError(f'Duplicate image: {img.path}')

            image_paths.add(img.path)

            validate_target(target)

            (height, width), _ = img.get_info(self.images_dir)

            if self.target_type in (BBOX, POLYGON):
                for annotations in target.values():
                    for annotation in annotations:
                        target_height, target_width = annotation.get_shape()

                        if target_height > height or target_width > width:
                            raise ValueError(f'Target exceeds image boundaries: {img.path}')

            elif self.target_type == RLE:
                for annotation in target.values():
                    if annotation.get_min_pixels() > height * width:
                        raise ValueError(f'RLE exceeds image boundaries: {img.path}')         

    @staticmethod
    def _validate_cls_targets(
        targets: list[int]
    ) -> None:
        validator.validate_object(targets, list)

        for target in targets:
            validator.validate_int(target)

    @staticmethod
    def _validate_bbox_targets(
        targets: dict[int, list[bbox]]
    ) -> None:
        validator.validate_object(targets, dict)

        for class_id, bbox_list in targets.items():
            validator.validate_int(class_id)
            validator.validate_object(bbox_list, list)

            if len(bbox_list) == 0:
                raise ValueError('Bbox list must not be empty')
            
            for bound_box in bbox_list:
                validator.validate_object(bound_box, bbox)

    @staticmethod
    def _validate_rle_targets(
        targets: dict[int, rle]
    ) -> None:
        validator.validate_object(targets, dict)

        for class_id, rle_code in targets.items():
            validator.validate_int(class_id)
            validator.validate_object(rle_code, rle)   

            if rle_code.get_min_pixels() == 0:
                raise ValueError('RLE must not be empty')  

    @staticmethod
    def _validate_polygon_targets(
        targets: dict[int, list[polygon]]
    ) -> None:
        validator.validate_object(targets, dict)

        for class_id, polygon_list in targets.items():
            validator.validate_int(class_id)
            validator.validate_object(polygon_list, list)

            if len(polygon_list) == 0:
                    raise ValueError('Polygon list must not be empty')
            
            for pol in polygon_list:
                validator.validate_object(pol, polygon)