"""Temperature scaling (Guo et al., 2017) fitted on the dev split; lowers ECE without
changing the predicted class."""
import numpy as np
from scipy.optimize import minimize_scalar


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def apply_temperature(logits: np.ndarray, t: float) -> np.ndarray:
    return softmax(logits / t)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    def nll(t):
        p = apply_temperature(logits, t)
        return -np.log(p[np.arange(len(y)), y] + 1e-12).mean()
    return float(minimize_scalar(nll, bounds=(0.05, 20.0), method="bounded").x)
