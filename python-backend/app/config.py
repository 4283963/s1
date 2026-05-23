import cv2
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = BASE_DIR / "uploads"
PROCESSED_DIR = BASE_DIR / "processed"
TILE_DIR = BASE_DIR / "tiles"

TILE_SIZE = 256

MAX_FULL_LOAD_MB = 50

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
TILE_DIR.mkdir(parents=True, exist_ok=True)

CLAHE_CLIP_LIMIT = 2.0
CLAHE_TILE_GRID_SIZE = (8, 8)

BG_MORPH_KERNEL_SIZE = (15, 15)
BG_ITERATIONS = 3

SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}
