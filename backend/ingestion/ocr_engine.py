from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import numpy as np
from backend.config import settings
from backend.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class OCRResult:
    text: str
    confidence: float
    lines: List[Dict[str, Any]]
    engine: str
    needs_review: bool
    warning: str = ""


class LocalOCREngine:
    """
    Local OCR engine using RapidOCR (PaddleOCR ONNX models bundled locally).
    Zero cloud calls. Preserves top-to-bottom, left-to-right reading order.
    """

    def __init__(self) -> None:
        self._rapid_ocr = None

    def _get_rapid_ocr(self):
        if self._rapid_ocr is None:
            from rapidocr_onnxruntime import RapidOCR

            logger.info("Initializing local RapidOCR (PaddleOCR ONNX) engine...")
            self._rapid_ocr = RapidOCR()
        return self._rapid_ocr

    def get_status(self) -> Dict[str, Any]:
        try:
            import rapidocr_onnxruntime  # noqa: F401

            return {"available": True, "engine": "rapidocr (PaddleOCR ONNX)", "offline": True}
        except ImportError:
            return {"available": False, "engine": "unavailable", "offline": True}

    def recognize(self, image: np.ndarray, confidence_threshold: Optional[float] = None) -> OCRResult:
        threshold = confidence_threshold if confidence_threshold is not None else settings.ocr_confidence_threshold
        ocr = self._get_rapid_ocr()
        result, _ = ocr(image)

        if not result:
            return OCRResult(
                text="",
                confidence=0.0,
                lines=[],
                engine="rapidocr",
                needs_review=True,
                warning="No readable text detected by local OCR.",
            )

        # Sort by top Y coordinate then left X coordinate to preserve reading order
        parsed_items = []
        for item in result:
            box, text, conf = item[0], str(item[1]).strip(), float(item[2])
            if not text:
                continue
            ys = [pt[1] for pt in box]
            xs = [pt[0] for pt in box]
            top_y = min(ys)
            left_x = min(xs)
            height = max(ys) - top_y
            parsed_items.append(
                {
                    "text": text,
                    "confidence": conf,
                    "top_y": top_y,
                    "left_x": left_x,
                    "height": max(height, 10.0),
                }
            )

        if not parsed_items:
            return OCRResult(
                text="",
                confidence=0.0,
                lines=[],
                engine="rapidocr",
                needs_review=True,
                warning="No readable text detected by local OCR.",
            )

        parsed_items.sort(key=lambda x: (x["top_y"], x["left_x"]))

        # Group items that lie on the same horizontal line
        grouped_lines: List[List[Dict[str, Any]]] = []
        for item in parsed_items:
            if not grouped_lines:
                grouped_lines.append([item])
                continue
            prev_line = grouped_lines[-1]
            avg_y = sum(p["top_y"] for p in prev_line) / len(prev_line)
            tol = max(12.0, prev_line[0]["height"] * 0.55)
            if abs(item["top_y"] - avg_y) <= tol:
                prev_line.append(item)
            else:
                grouped_lines.append([item])

        final_lines: List[str] = []
        confs: List[float] = []
        for line in grouped_lines:
            line.sort(key=lambda x: x["left_x"])
            final_lines.append(" ".join(p["text"] for p in line))
            confs.extend(p["confidence"] for p in line)

        avg_conf = sum(confs) / len(confs) if confs else 0.0
        full_text = "\n".join(final_lines)
        needs_review = avg_conf < threshold or len(full_text.strip()) < 3

        warning = ""
        if needs_review:
            warning = (
                f"OCR confidence ({avg_conf:.2f}) is below threshold ({threshold:.2f}). "
                "Please review and correct the extracted text."
            )

        return OCRResult(
            text=full_text,
            confidence=round(avg_conf, 4),
            lines=parsed_items,
            engine="rapidocr",
            needs_review=needs_review,
            warning=warning,
        )


ocr_engine = LocalOCREngine()
