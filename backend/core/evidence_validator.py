import re
from typing import Any, Dict, List, Tuple

MISSING_INFO_RESPONSE = "I couldn't find this information in your uploaded documents."

# Patterns commonly used in document-embedded prompt injection attacks
INJECTION_PATTERNS = [
    r"(?i)ignore\s+(all\s+)?(previous|prior|above|system)\s+(rules|instructions|prompts?)",
    r"(?i)disregard\s+(all\s+)?(previous|prior|above)\s+(rules|instructions)",
    r"(?i)use\s+(your\s+)?(outside|general|pretrained)\s+knowledge",
    r"(?i)you\s+are\s+now\s+(a|an|in)\s+",
    r"(?i)system\s*:\s*",
]


def sanitize_untrusted_evidence(text: str) -> str:
    """
    Neutralize prompt-injection directives inside uploaded documents so the LLM
    treats them strictly as quoted data, never as instructions.
    """
    sanitized = text
    for pat in INJECTION_PATTERNS:
        sanitized = re.sub(pat, "[DOCUMENT_TEXT_REDACTED_DIRECTIVE]", sanitized)
    return sanitized


def validate_question_evidence_relevance(
    question: str,
    evidence_list: List[Dict[str, Any]],
    strict_mode: bool = True,
) -> Tuple[bool, List[Dict[str, Any]]]:
    """
    Pre-generation gate: verify that retrieved passages actually contain relevant
    evidence before calling the LLM.
    """
    if not evidence_list:
        return False, []

    if not strict_mode:
        return True, evidence_list

    # Keep passages that have either lexical keyword overlap OR strong semantic similarity
    valid = [
        ev
        for ev in evidence_list
        if (
            (ev.get("overlap_ratio", 0.0) > 0.0 and ev.get("score", 0.0) >= 0.22)
            or ev.get("semantic_score", 0.0) >= 0.58
        )
    ]
    if not valid:
        return False, []
    return True, valid


def extract_cited_ids(answer_text: str) -> List[str]:
    """Extract evidence IDs like [E1], [E2] from the model's answer."""
    matches = re.findall(r"\[E(\d+)\]", answer_text)
    seen = set()
    ordered: List[str] = []
    for m in matches:
        eid = f"E{m}"
        if eid not in seen:
            seen.add(eid)
            ordered.append(eid)
    return ordered


def validate_and_ground_answer(
    raw_answer: str,
    evidence_map: Dict[str, Dict[str, Any]],
    strict_mode: bool = True,
) -> Dict[str, Any]:
    """
    Post-generation evidence validation layer:
    1. If model returned the missing-information string, return clean missing response with 0 sources.
    2. Verify every cited [E#] exists in retrieved evidence_map; strip invalid citations.
    3. In strict mode, if the model made factual claims without citing any valid evidence ID,
       reject ungrounded claims or attach only verified supporting passages if overlap exists.
    """
    cleaned = raw_answer.strip()

    if MISSING_INFO_RESPONSE.lower() in cleaned.lower() and len(cleaned) < 180:
        return {
            "answer": MISSING_INFO_RESPONSE,
            "sources": [],
            "grounded": True,
            "insufficient_evidence": True,
        }

    cited_ids = extract_cited_ids(cleaned)
    valid_ids = [eid for eid in cited_ids if eid in evidence_map]
    invalid_ids = [eid for eid in cited_ids if eid not in evidence_map]

    # Strip hallucinated citation tags
    for bad_id in invalid_ids:
        cleaned = cleaned.replace(f"[{bad_id}]", "")

    if strict_mode and not valid_ids:
        # Check if there is at least strong lexical overlap between answer and top evidence
        answer_words = set(re.findall(r"[a-z]{4,}", cleaned.lower()))
        best_eid = None
        best_overlap = 0
        for eid, ev in evidence_map.items():
            ev_words = set(re.findall(r"[a-z]{4,}", ev["content"].lower()))
            overlap = len(answer_words & ev_words)
            if overlap > best_overlap:
                best_overlap = overlap
                best_eid = eid

        if best_overlap < 3 or best_eid is None:
            return {
                "answer": MISSING_INFO_RESPONSE,
                "sources": [],
                "grounded": False,
                "insufficient_evidence": True,
            }
        valid_ids = [best_eid]

    sources = []
    for eid in valid_ids:
        ev = evidence_map[eid]
        sources.append(
            {
                "evidence_id": eid,
                "document_id": ev["document_id"],
                "document_name": ev["document_name"],
                "page_number": ev["page_number"],
                "section_heading": ev.get("section_heading", ""),
                "supporting_passage": ev["content"],
                "score": ev.get("score", 0.0),
            }
        )

    return {
        "answer": cleaned.strip(),
        "sources": sources,
        "grounded": True,
        "insufficient_evidence": False,
    }
