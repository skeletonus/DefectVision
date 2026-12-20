"""Общие операции над числовыми выходами."""

import numpy as np


def sigmoid(logits: np.ndarray) -> np.ndarray:
    values = np.asarray(logits, dtype=np.float32)
    return np.exp(-np.logaddexp(0.0, -values))
