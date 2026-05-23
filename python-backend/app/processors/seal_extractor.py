import cv2
import numpy as np


def extract_red_seal(img: np.ndarray, roi: tuple = None) -> np.ndarray:
    if roi:
        x, y, w, h = roi
        x, y, w, h = int(x), int(y), int(w), int(h)
        img = img[y:y + h, x:x + w]

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    lower_red1 = np.array([0, 40, 40])
    upper_red1 = np.array([15, 255, 255])
    lower_red2 = np.array([165, 40, 40])
    upper_red2 = np.array([180, 255, 255])

    mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
    mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
    mask = cv2.bitwise_or(mask1, mask2)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)

    mask = cv2.GaussianBlur(mask, (3, 3), 0)

    result = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    result[:, :, 3] = mask

    gray = np.any(result[:, :, :3] > 0, axis=2)
    coords = np.where(gray)
    if len(coords[0]) > 0:
        y_min, y_max = coords[0].min(), coords[0].max()
        x_min, x_max = coords[1].min(), coords[1].max()
        result = result[y_min:y_max + 1, x_min:x_max + 1]

    return result


def extract_red_seal_polygon(img: np.ndarray, polygon: list) -> np.ndarray:
    h, w = img.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)

    pts = np.array(polygon, dtype=np.int32)
    pts = pts.reshape((-1, 1, 2))
    cv2.fillPoly(mask, [pts], 255)

    masked_img = cv2.bitwise_and(img, img, mask=mask)

    result = extract_red_seal(masked_img)

    return result
