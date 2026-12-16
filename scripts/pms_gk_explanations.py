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


def _strip_answer_suffix_loops(ans_text, body):
    """Drop fragments left when a previous rewrite split the answer on a decimal point.

    'Rs18.771 trillion' was repeatedly reduced to a leading '771 trillion.'."""
    ans_cf = ans_text.casefold()
    body = body.lstrip()
    for _ in range(40):
        body = body.lstrip(" .")
        m = re.match(r"(.{1,160}?)\.\s*", body)
        if not m:
            break
        frag = m.group(1).strip()
        frag_cf = frag.casefold()
        if not frag_cf or frag_cf == ans_cf:
            break
        if ans_cf.endswith(frag_cf) and (len(frag_cf) >= 2 or frag_cf.isdigit()):
            body = body[m.end():]
            continue
        break
    body = re.sub(r"(.{12,180}?)(?:\s+\1)+", r"\1", body, flags=re.I)
    return body.strip()


def rewrite_explanation(q):
    """Return (new_explanation, changed: bool).

    Keeps the existing factual sentence. Only repairs the 'Correct answer:' prefix
    and the decimal-split duplication loop. Does not invent new wording.
    """
    old_raw = (q.get("explanation") or "").strip()
    ans = q.get("answer")
    opts = q.get("options") or {}
    if ans not in opts:
        return old_raw, False
    ans_text = str(opts[ans]).strip()
    body = _clean_body(old_raw)
    lead = re.compile(r"^correct answer:\s*" + re.escape(ans_text) + r"\.\s*", re.I)
    while True:
        m = lead.match(body)
        if not m:
            break
        body = body[m.end():]
    if body.lower().startswith("correct answer:"):
        body = re.sub(r"(?i)^correct answer:\s*", "", body)
        if body.lower().startswith(ans_text.lower()):
            body = body[len(ans_text):].lstrip(" .")
    body = _strip_answer_suffix_loops(ans_text, body)
    body = body.lstrip(" .—–-")
    prefix = f"Correct answer: {ans_text}."
    parts = [prefix]
    if body and len(body) > 8:
        if body[-1] not in ".?!":
            body += "."
        parts.append(body)
    note = KNOWN_PDF_CONFLICTS.get(q["id"])
    if note and note not in " ".join(parts):
        parts.append(note)
    new = re.sub(r"\s+", " ", " ".join(parts)).strip()
    return new, new != old_raw