from abc import ABC, abstractmethod


class trainable_model_interface(ABC):

    @abstractmethod
    def train(self, ds, **kwargs):
        pass

    @abstractmethod
    def load_weights(self, path):
        pass

    @abstractmethod
    def save_weights(self, path):
        pass