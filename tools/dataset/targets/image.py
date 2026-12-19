from pathlib import Path
from PIL import Image, UnidentifiedImageError
from PIL.Image import DecompressionBombError

import numpy as np

from ...validator import validator

IMAGE_FORMATS = {
    '.jpg': 'JPEG',
    '.jpeg': 'JPEG',
    '.png': 'PNG'
}


class image:
    def __init__(
        self,
        path: Path | str,
        images_dir: Path | str
    ):
        images_dir = validator.validate_dir(images_dir)
        self.path = self._validate_image(path, images_dir)

    @staticmethod
    def _validate_image(
        path: Path | str,
        images_dir: Path
    ) -> Path:
        
        validator.validate_object(path, (Path, str))
        path = Path(path)

        if path.is_absolute() or path.parent != Path('.'):
            raise ValueError(f'Invalid image filename: {path}')

        validator.validate_file(images_dir / path, list(IMAGE_FORMATS))

        try:
            with Image.open(images_dir / path) as img:
                if img.format != IMAGE_FORMATS[path.suffix.lower()]:
                    raise ValueError('Image format does not match extension')

                validator.validate_shape((img.height, img.width))
                img.verify()

                return path

        except (UnidentifiedImageError, DecompressionBombError, OSError) as e:
            raise ValueError(f'Invalid image: {path}') from e

    def get_info(
        self,
        images_dir: Path
    ) -> tuple[tuple[int, int], tuple[str, ...]]:
        images_dir = validator.validate_dir(images_dir)
        
        with Image.open(images_dir / self.path) as img:
            return (img.height, img.width), img.getbands()

    def load(self, images_dir: Path | str) -> np.ndarray:
        validator.validate_dir(images_dir)

        path = Path(images_dir) / self.path
        validator.validate_file(path)

        with Image.open(path) as img:
            return np.array(img)