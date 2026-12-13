import numpy as np
from pathlib import Path

class validator:
    @staticmethod
    def validate_object(
        obj: object,
        expected_types: tuple[type, ...] | type
    ) -> None:
        if obj is None:
            raise ValueError("Object is None")

        if isinstance(expected_types, type): # если передан 1 тип, то переводим его в кортеж
            expected_types = (expected_types,) 

        if not isinstance(obj, expected_types):
            raise TypeError(f"Object must be of type {[expected_type.__name__ for expected_type in expected_types]}: {obj}")
    
    @staticmethod
    def validate_int(
        value: int, 
        ge: int = 0,
        le: int = None
    ) -> None:
        
        if value is None:
            raise ValueError("Object is None")

        expected_types = (int, np.integer)
        if isinstance(value, bool) or not isinstance(value, expected_types):
            raise TypeError(f"Object must be of type {[expected_type.__name__ for expected_type in expected_types]}: {value}")

        if not ge <= value:
            raise ValueError(f"Value must be greater or equal to {ge}: {value}")
        if le is not None:
            if not value <=le:
                raise ValueError(f"Value must be lower or equal to {le}: {value}")


    @staticmethod
    def validate_float(
        value: float,
        ge: float = 0,
        le: float = None
        ) -> None:
        validator.validate_object(value, (float, np.floating))

        if not np.isfinite(value): # проверка на nan inf -inf
            raise ValueError("Value must be finite")

        if not ge <= value:
            raise ValueError(f"Value must be greater or equal to {ge}: {value}")
        if le is not None:
            if not value <=le:
                raise ValueError(f"Value must be lower or equal to {le}: {value}")

    @staticmethod
    def validate_str(value: str, valid_values: list[str]) -> str:
        validator.validate_object(value, str)

        value = value.lower().strip()

        if value == "":
            raise ValueError(f'String value must not be empty')

        if value not in valid_values:
            raise ValueError(f'String value must be between: {valid_values}')

        return value
    
    @staticmethod
    def validate_shape(shape: tuple[int, int]) -> None:
        validator.validate_object(shape, tuple)

        if len(shape) != 2:
            raise ValueError(f'Shape length must be 2: {shape}')
        
        for item in shape:
            validator.validate_int(item, ge=1)

    @staticmethod
    def validate_path(path: Path | str) -> Path:
        validator.validate_object(path, (Path, str))
        path = Path(path)
        
        if not path.exists():
            raise FileNotFoundError(f"Path does not exist: {path}")

        return path

    @staticmethod
    def validate_dir(dir: Path | str) -> Path:
        dir = validator.validate_path(dir)

        if not dir.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {dir}")

        if not any(dir.iterdir()):
            raise ValueError(f"Directory is empty: {dir}")

        return dir

    @staticmethod
    def validate_file(file: Path | str, valid_formats: list[str]) -> Path:
        file = validator.validate_path(file)

        if not file.is_file():
            raise ValueError(f"Path is not a file {file}")

        file_format = file.suffix.lower()
        if file_format not in valid_formats:
            raise ValueError(f"File`s format '{file_format}' not in valid: {valid_formats}")

        return file