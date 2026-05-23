import cv2
import numpy as np
from app.config import CLAHE_CLIP_LIMIT, CLAHE_TILE_GRID_SIZE, BG_MORPH_KERNEL_SIZE, BG_ITERATIONS


def enhance_contrast(
    channel: np.ndarray,
    clip_limit: float = CLAHE_CLIP_LIMIT,
    tile_grid_size: tuple = CLAHE_TILE_GRID_SIZE
) -> np.ndarray:
    clahe = cv2.createCLAHE(
        clipLimit=clip_limit,
        tileGridSize=tile_grid_size
    )
    return clahe.apply(channel)


def remove_background(
    img: np.ndarray,
    morph_size: int = BG_MORPH_KERNEL_SIZE[0],
    iterations: int = BG_ITERATIONS
) -> np.ndarray:
    if len(img.shape) == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img

    kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT, (morph_size, morph_size)
    )
    bg = cv2.morphologyEx(
        gray, cv2.MORPH_OPEN, kernel, iterations=iterations
    )

    bg = cv2.GaussianBlur(bg, (0, 0), sigmaX=morph_size / 4)

    bg = cv2.min(gray, bg)
    diff = cv2.subtract(gray, bg)
    diff = cv2.normalize(diff, None, 0, 255, cv2.NORM_MINMAX)

    if len(img.shape) == 3:
        diff_color = cv2.cvtColor(diff, cv2.COLOR_GRAY2BGR)
        return diff_color
    return diff


def process_tile(
    tile: np.ndarray,
    contrast_clip: float = CLAHE_CLIP_LIMIT,
    bg_morph_size: int = BG_MORPH_KERNEL_SIZE[0]
) -> np.ndarray:
    result = tile.copy()

    if len(result.shape) == 3:
        lab = cv2.cvtColor(result, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        l = enhance_contrast(l, clip_limit=contrast_clip)
        lab = cv2.merge([l, a, b])
        result = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    else:
        result = enhance_contrast(result, clip_limit=contrast_clip)

    result = remove_background(result, morph_size=bg_morph_size)

    return result
