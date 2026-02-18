import numpy as np

# 6 safe mid-frequency AC positions (same as V1)
COEFFS = [(2, 3), (3, 2), (3, 4), (4, 3), (2, 4), (4, 2)]


def dct2(block: np.ndarray) -> np.ndarray:
    """
    2D DCT using FFT (same behavior as V1)
    """
    return np.round(np.real(np.fft.fft2(block)))


def idct2(block: np.ndarray) -> np.ndarray:
    """
    2D inverse DCT using FFT (same behavior as V1)
    """
    return np.round(np.real(np.fft.ifft2(block)))
