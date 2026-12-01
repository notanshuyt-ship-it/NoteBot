import cv2
import numpy as np
from backend.ingestion.image_processor import is_image_unreadable, preprocess_document_image
from backend.ingestion.ocr_engine import ocr_engine


def test_unreadable_blank_image_flagged(tmp_path):
    blank = np.full((300, 400, 3), 240, dtype=np.uint8)
    img_path = tmp_path / "blank.png"
    cv2.imwrite(str(img_path), blank)

    pages = preprocess_document_image(img_path, preprocess=True)
    assert len(pages) == 1
    _, gray = pages[0]
    unreadable, reason = is_image_unreadable(gray)
    assert unreadable is True
    assert len(reason) > 0


def test_printed_text_image_ocr(tmp_path):
    img = np.full((260, 900, 3), 255, dtype=np.uint8)
    cv2.putText(img, "Corrosion is the destruction of metals", (30, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 0), 3)
    img_path = tmp_path / "printed.png"
    cv2.imwrite(str(img_path), img)

    pages = preprocess_document_image(img_path, preprocess=False)
    _, gray = pages[0]
    res = ocr_engine.recognize(gray)
    assert "corrosion" in res.text.lower() or "metals" in res.text.lower()
    assert res.confidence > 0.3
