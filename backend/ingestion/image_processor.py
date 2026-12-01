from pathlib import Path
from typing import List, Tuple
import cv2
import numpy as np
from PIL import Image, ImageOps


def load_image_with_exif(image_path: Path) -> np.ndarray:
    """Load an image and apply EXIF orientation correction."""
    with Image.open(image_path) as pil_img:
        pil_img = ImageOps.exif_transpose(pil_img)
        rgb = pil_img.convert("RGB")
        arr = np.array(rgb)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def order_points(pts: np.ndarray) -> np.ndarray:
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def detect_and_warp_page(image: np.ndarray) -> np.ndarray:
    """Detect page boundaries and apply 4-point perspective correction if a clear page quad exists."""
    h, w = image.shape[:2]
    if h < 100 or w < 100:
        return image

    ratio = 800.0 / max(h, w)
    resized = cv2.resize(image, (int(w * ratio), int(h * ratio))) if ratio < 1.0 else image.copy()
    scale = 1.0 / ratio if ratio < 1.0 else 1.0

    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 50, 150)

    contours, _ = cv2.findContours(edged, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]

    img_area = resized.shape[0] * resized.shape[1]
    for c in contours:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4 and cv2.contourArea(approx) > 0.35 * img_area:
            pts = approx.reshape(4, 2).astype("float32") * scale
            rect = order_points(pts)
            (tl, tr, br, bl) = rect
            width_a = np.linalg.norm(br - bl)
            width_b = np.linalg.norm(tr - tl)
            max_w = max(int(width_a), int(width_b))
            height_a = np.linalg.norm(tr - br)
            height_b = np.linalg.norm(tl - bl)
            max_h = max(int(height_a), int(height_b))
            if max_w > 100 and max_h > 100:
                dst = np.array(
                    [[0, 0], [max_w - 1, 0], [max_w - 1, max_h - 1], [0, max_h - 1]],
                    dtype="float32",
                )
                m = cv2.getPerspectiveTransform(rect, dst)
                return cv2.warpPerspective(image, m, (max_w, max_h))
    return image


def deskew_image(gray: np.ndarray) -> np.ndarray:
    """Correct small rotation skew using minimum-area bounding box of foreground pixels."""
    coords = np.column_stack(np.where(gray < 200))
    if len(coords) < 50:
        return gray
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    if abs(angle) < 0.5 or abs(angle) > 15:
        return gray
    (h, w) = gray.shape[:2]
    center = (w // 2, h // 2)
    m = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(gray, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def remove_shadows_and_enhance(gray: np.ndarray) -> np.ndarray:
    """Normalize uneven lighting/shadows and enhance local contrast."""
    dilated = cv2.dilate(gray, np.ones((7, 7), np.uint8))
    bg = cv2.medianBlur(dilated, 21)
    diff = 255 - cv2.absdiff(gray, bg)
    norm = cv2.normalize(diff, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8UC1)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(norm)
    denoised = cv2.fastNlMeansDenoising(enhanced, None, h=8, templateWindowSize=7, searchWindowSize=21)
    return denoised


def split_multipage_if_needed(image: np.ndarray) -> List[np.ndarray]:
    """
    Detect if a wide landscape photograph contains two side-by-side notebook/book pages
    separated by a vertical dark/gutter crease near the center.
    """
    h, w = image.shape[:2]
    if w < h * 1.35 or w < 600:
        return [image]

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    mid_start = int(w * 0.42)
    mid_end = int(w * 0.58)
    col_means = gray[:, mid_start:mid_end].mean(axis=0)
    min_idx = int(np.argmin(col_means))
    overall_mean = float(gray.mean())
    gutter_val = float(col_means[min_idx])

    # Clear dark spine/gutter in the middle
    if gutter_val < overall_mean * 0.72:
        split_x = mid_start + min_idx
        return [image[:, :split_x], image[:, split_x:]]
    return [image]


def preprocess_document_image(image_path: Path, preprocess: bool = True) -> List[Tuple[np.ndarray, np.ndarray]]:
    """
    Full preprocessing pipeline.
    Returns list of (color_or_page_bgr, enhanced_gray) tuples, one per detected page.
    """
    bgr = load_image_with_exif(image_path)
    pages = split_multipage_if_needed(bgr)
    processed: List[Tuple[np.ndarray, np.ndarray]] = []
    for page_bgr in pages:
        if not preprocess:
            gray = cv2.cvtColor(page_bgr, cv2.COLOR_BGR2GRAY)
            processed.append((page_bgr, gray))
            continue
        warped = detect_and_warp_page(page_bgr)
        gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
        deskewed = deskew_image(gray)
        enhanced = remove_shadows_and_enhance(deskewed)
        processed.append((warped, enhanced))
    return processed


def is_image_unreadable(gray: np.ndarray) -> Tuple[bool, str]:
    """
    Check if an image is too blurry, dark, or uniform to contain readable text.
    """
    if gray.size == 0:
        return True, "Empty image."
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    std_dev = float(gray.std())
    if std_dev < 8.0:
        return True, "Image has almost no contrast or detail."
    if lap_var < 12.0 and std_dev < 20.0:
        return True, "Image is too blurry or low-contrast for reliable OCR."
    return False, ""
