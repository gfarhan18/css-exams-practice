#!/usr/bin/env python3
"""Rewrite PMS GK explanations: lead with 'Correct answer:' + context."""
import re

KNOWN_PDF_CONFLICTS = {
    3771: "The Ghazwat count varies in sources (27 vs 28); this key uses 27. See also Q4611 on Sariyya.",
    4109: "PDF key: Sindhi (early Alor tradition). Q5355 marks Persian (Shah Waliullah, 1737); both are cited in scholarship.",
    4611: "Sariyya = expedition the Prophet ﷺ did not lead personally. Related count note at Q3771.",
    5355: "PDF key: Persian (Shah Waliullah, 1737). Q4109 marks Sindhi (9th-c. Alor tradition).",
}

SOURCE_RE = re.compile(r"\s*Source:\s*PMS GK PDF[^.]*\.?\s*$", re.I | re.M)


def _clean_body(text):
    t = (text or "").strip()
    t = re.sub(r"\s*⚠[^\n]*", "", t)
    t = re.sub(r"^Full key:\s*", "", t, flags=re.I)
    t = re.sub(r"^The PDF key marks\s*", "", t, flags=re.I)
    t = SOURCE_RE.sub("", t).strip()
    t = re.sub(r"\s+", " ", t).strip()
    return t


def rewrite_explanation(q):
    """Return (new_explanation, changed: bool)."""
    old_raw = (q.get("explanation") or "").strip()
    ans = q.get("answer")
    opts = q.get("options") or {}
    if ans not in opts:
        return old_raw, False
    ans_text = str(opts[ans]).strip()
    body = _clean_body(old_raw)
    body = re.sub(r"(?:Correct answer:\s*[^.]+\.\s*)+", "", body, flags=re.I)

    # Drop redundant leading copy of the answer
    if body.lower().startswith(ans_text.lower()):
        body = body[len(ans_text) :].lstrip(" .—–-")
    body = re.sub(r"^\(\s*≈[^)]+\)\s*", "", body)
    if body.lower().startswith("(") and ")" in body[:40]:
        body = body.split(")", 1)[-1].strip()

    prefix = f"Correct answer: {ans_text}."
    parts = [prefix]
    body = body.lstrip(" .—–-")
    if body and len(body) > 8:
        if not body.endswith("."):
            body += "."
        parts.append(body)
    note = KNOWN_PDF_CONFLICTS.get(q["id"])
    if note and note not in " ".join(parts):
        parts.append(note)
    new = " ".join(parts)
    new = re.sub(r"\s+", " ", new).strip()
    changed = new != old_raw
    return new, changed