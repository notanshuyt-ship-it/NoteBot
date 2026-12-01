from pathlib import Path
from typing import List, Optional, Tuple
import cv2
import numpy as np
from PIL import Image
from backend.config import settings
from backend.ingestion.ocr_engine import OCRResult, ocr_engine
from backend.utils.logging import get_logger

logger = get_logger(__name__)


class HandwritingOCREngine:
    """
    Local handwriting recognition pipeline.
    1. Detects line regions using OpenCV horizontal projection / morphological dilation.
    2. If a local TrOCR model is present in local_models/trocr-base-handwritten or HF cache,
       recognizes each line with TrOCR (strictly local_files_only=True).
    3. Otherwise uses RapidOCR on enhanced grayscale and flags low-confidence sections for manual review.
    """

    def __init__(self) -> None:
        self._processor = None
        self._model = None
        self._trocr_checked = False
        self._trocr_available = False

    def _resolve_trocr_path(self) -> Optional[str]:
        local_dir = settings.local_models_dir / "trocr-base-handwritten"
        if local_dir.exists() and any(local_dir.iterdir()):
            return str(local_dir)
        return None

    def _try_load_trocr(self) -> bool:
        if self._trocr_checked:
            return self._trocr_available
        self._trocr_checked = True
        local_path = self._resolve_trocr_path()
        if not local_path:
            self._trocr_available = False
            return False
        try:
            from transformers import TrOCRProcessor, VisionEncoderDecoderModel

            logger.info(f"Loading local TrOCR handwriting model from {local_path}")
            self._processor = TrOCRProcessor.from_pretrained(local_path, local_files_only=True)
            self._model = VisionEncoderDecoderModel.from_pretrained(local_path, local_files_only=True)
            self._trocr_available = True
        except Exception as e:
            logger.warning(f"Local TrOCR not available: {e}")
            self._trocr_available = False
        return self._trocr_available

    @staticmethod
    def segment_text_lines(gray: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Detect horizontal text line bounding boxes (x, y, w, h) in reading order."""
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (35, 3))
        dilated = cv2.dilate(thresh, kernel, iterations=1)
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        boxes: List[Tuple[int, int, int, int]] = []
        img_h, img_w = gray.shape[:2]
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if w > 25 and h > 10 and w < img_w * 0.99 and h < img_h * 0.5:
                boxes.append((x, y, w, h))
        boxes.sort(key=lambda b: (b[1], b[0]))
        return boxes

    def recognize_handwriting(self, gray: np.ndarray, bgr: Optional[np.ndarray] = None) -> OCRResult:
        if self._try_load_trocr() and self._processor is not None and self._model is not None:
            boxes = self.segment_text_lines(gray)
            if not boxes:
                boxes = [(0, 0, gray.shape[1], gray.shape[0])]
            lines_text: List[str] = []
            source_img = bgr if bgr is not None else cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            for (x, y, w, h) in boxes:
                crop = source_img[max(0, y - 4) : y + h + 4, max(0, x - 4) : x + w + 4]
                pil_crop = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
                pixel_values = self._processor(images=pil_crop, return_tensors="pt").pixel_values
                generated_ids = self._model.generate(pixel_values, max_new_tokens=96)
                text = self._processor.batch_decode(generated_ids, skip_special_tokens=True)[0].strip()
                if text:
                    lines_text.append(text)
            full_text = "\n".join(lines_text)
            needs_review = len(full_text.strip()) < 3
            return OCRResult(
                text=full_text,
                confidence=0.75 if full_text else 0.0,
                lines=[{"text": t} for t in lines_text],
                engine="trocr-local",
                needs_review=needs_review,
                warning="No handwriting text extracted." if needs_review else "",
            )

        # Fallback to RapidOCR on preprocessed image
        res = ocr_engine.recognize(gray)
        # If RapidOCR got very low confidence, flag for manual review
        return OCRResult(
            text=res.text,
            confidence=res.confidence,
            lines=res.lines,
            engine=f"{res.engine}+handwriting_preprocess",
            needs_review=res.needs_review,
            warning=res.warning,
        )


handwriting_ocr = HandwritingOCREngine()
