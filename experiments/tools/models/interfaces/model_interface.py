from abc import ABC, abstractmethod


class model_interface(ABC):

    @abstractmethod
    def preprocess(self, inputs):
        pass

    @abstractmethod
    def predict(self, inputs):
        pass

    @abstractmethod
    def postprocess(self, outputs):
        pass

    @abstractmethod
    def evaluate(self, ds):
        pass

    def run(self, inputs):
        inputs = self.preprocess(inputs)
        outputs = self.predict(inputs)
        return self.postprocess(outputs)