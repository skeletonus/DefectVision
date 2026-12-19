from abc import ABC, abstractmethod


class exportable_model_interface(ABC):

    @abstractmethod
    def export(self, path, model_format, **kwargs):
        pass