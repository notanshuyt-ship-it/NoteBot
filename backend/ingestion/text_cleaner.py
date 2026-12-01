import re


def clean_extracted_text(text: str) -> str:
    """
    Clean and normalize extracted text while preserving paragraph boundaries,
    lists, headings, and mathematical symbols.
    """
    if not text:
        return ""

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Fix hyphenated line-breaks (e.g., "corro-\nsion" -> "corrosion")
    text = re.sub(r"([A-Za-z])-\n([A-Za-z])", r"\1\2", text)

    # Collapse excessive spaces/tabs on each line
    lines = []
    for line in text.split("\n"):
        cleaned_line = re.sub(r"[ \t]+", " ", line).strip()
        lines.append(cleaned_line)

    normalized = "\n".join(lines)
    # Collapse 3+ consecutive newlines to 2 (preserve paragraph breaks)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()
