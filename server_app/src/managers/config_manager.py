from pathlib import Path
import inspect
import warnings
from typing import Any

import yaml

class config_manager:
    def __init__(
            self, 
            default_path: Path | None = None,
            local_path: Path | None = None
        ):
        self.default = {}
        self.local = {}

        if default_path is not None:
            with open(default_path, 'r', encoding='utf-8') as c:
                self.default = yaml.safe_load(c) or {}

        if local_path is not None and local_path.is_file():
            with open(local_path, 'r', encoding='utf-8') as c:
                self.local = yaml.safe_load(c) or {}

    def _validate_config(
            self, 
            cls: type, 
            config_params: dict[str, Any]
        ) -> dict[str, Any]:
        """
        Валидирует полученный конфиг
        """
        cls_params = inspect.signature(cls).parameters
                
        unknown_params = config_params.keys() - cls_params.keys()
        if unknown_params:
            warnings.warn(f'{cls.__name__}: unknown parameters {unknown_params}')

        config_params = {
            key: value
            for key, value in config_params.items()
            if key in cls_params
        }

        missing_params = cls_params.keys() - config_params.keys()
        for param in missing_params:
            value = cls_params[param].default
            if value is inspect.Parameter.empty:
                raise ValueError(f'{cls.__name__}: missing required parameter "{param}"')
            
            warnings.warn(
                f'{cls.__name__}: missing parameter "{param}". Using default value from method signature: {value}'
            )

        return config_params

    def create_object_by_config(
            self, 
            cls: type, 
            default: dict[str, Any], 
            local: dict[str, Any] = None,
            **kwargs
        ) -> Any:
        """
        Определяет итоговый набор конфигов, валидирует их и создает объект
        """
        config_params =  default | (local or {}) | kwargs

        config_params = self._validate_config(cls, config_params)

        return cls(**config_params)