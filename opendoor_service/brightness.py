from __future__ import annotations

import cv2
import numpy as np


def calculate_brightness(frame: np.ndarray) -> float:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return float(gray.mean())


def is_low_brightness(frame: np.ndarray, threshold: float) -> tuple[bool, float]:
    value = calculate_brightness(frame)
    return value < threshold, value

