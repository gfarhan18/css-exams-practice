#!/usr/bin/env python3
"""Detect and fix off-type / off-domain MCQ distractors (answer unchanged)."""
import re

LETTERS = "ABCD"

PLACEHOLDER = re.compile(r"^Option [A-D]$", re.I)

GARBAGE = re.compile(
    r"(himalayan brown bear|high treason|about \d+ million|be patient|john dalton|"
    r"policy rate|transparency international|yesha jalal|equinox|madar-e-millat|"
    r"raised the policy rate|photosynthesis|customs moratorium|calcium hypochlorite|"
    r"sinoatrial|\bsa node\b|qubit|\bspree\b|volodymyr zelensky|mount everest|tangshan|"
    r"switzerland of pakistan|quaid-e-azam(?! solar))",
    re.I,
)


def _type_of(s):
    s = (s or "").strip()
    sl = s.lower()
    if not s:
        return "empty"
    if re.match(r"^rs\.?", sl) or "trillion" in sl or "billion" in sl:
        return "money"
    if "%" in s or "percent" in sl:
        return "percent"
    if re.search(r"−?\d+\s*°", s):
        return "temp"
    if re.match(r"^[\d,.−-]+$", s.replace("°C", "").strip()):
        return "numeric"
    if re.match(r"^\d{4}$", s):
        return "year"
    if len(s) < 60 and not s.endswith("?"):
        return "phrase"
    return "text"


def _same_type_family(a, b):
    if a == b:
        return True
    if a in ("money", "percent", "numeric", "temp", "year") and b in ("money", "percent", "numeric", "temp", "year"):
        return a == b or (a in ("numeric", "percent") and b in ("numeric", "percent"))
    return a == b == "phrase" or (a == "text" and b == "text")


def needs_fix(q):
    opts = q.get("options") or {}
    ans = q.get("answer")
    if ans not in opts:
        return False
    t = (q.get("text") or "").lower()
    at = _type_of(opts[ans])
    for L in LETTERS:
        if L == ans:
            continue
        v = opts[L] or ""
        if PLACEHOLDER.match(v.strip()):
            return True
        if GARBAGE.search(v):
            return True
        if "alternative a" in v.lower() or "alternative b" in v.lower():
            return True
        if "currency of" in t and not re.search(r"(dollar|peso|euro|franc|rupee|yen|lira|dirham|dinar|pound|rial|won)", v, re.I):
            if v.lower() not in ("peso", "dollar", "euro", "franc", "rupee", "bolivar", "yen", "dinar", "lempira"):
                if len(v.split()) <= 3 and v[0:1].isupper():
                    return True
        if not _same_type_family(at, _type_of(v)):
            return True
    return False


def _pool_for_question(q):
    t = (q.get("text") or "").lower()
    ans = q["options"][q["answer"]]
    if "expenditure head" in t or "budget" in t and "largest" in t:
        return ["Defence expenditure", "Federal PSDP", "Pensions & allowances", "Subsidies", "Development grants"]
    if "lucknow pact" in t:
        return ["Muslim League and the British Crown", "Congress and the British", "AIML and Khilafat Committee"]
    if "glacier" in t:
        return ["Siachen Glacier", "Baltoro Glacier", "Biafo Glacier", "Fedchenko Glacier"]
    if "currency of" in t or "official currency" in t or "currency" in t:
        correct_l = correct.lower()
        all_c = [
            "Peso", "Dollar", "Euro", "Franc", "Rupee", "Bolivar", "Yen", "Dinar",
            "Riyal", "Lira", "Ringgit", "Won", "Taka", "Baht",
        ]
        return [c for c in all_c if c.lower() not in correct_l and correct_l not in c.lower()]
    if "eternal city" in t or "seven hills" in t:
        return ["Istanbul", "Athens", "Paris", "Jerusalem", "Cairo", "Naples"]
    if "rectified spirit" in t or "ethanol" in t:
        return ["About 100%", "About 92%", "About 88%", "About 80%"]
    if "liquid nitrogen" in t:
        return ["−210 °C", "−183 °C", "−150 °C", "−100 °C"]
    if "franz ferdinand" in t or "world war" in t:
        return ["World War II", "The Cold War", "The Balkan Wars", "The Crimean War"]
    if _type_of(ans) == "money":
        return ["Rs10.5 trillion", "Rs14.2 trillion", "Rs19.8 trillion", "Rs8.6 trillion"]
    if _type_of(ans) == "percent":
        return ["About 92%", "About 88%", "About 100%", "About 80%"]
    if _type_of(ans) == "temp":
        return ["−180 °C", "−210 °C", "−150 °C", "−100 °C"]
    if _type_of(ans) == "phrase":
        return []
    return []


def _bad_distractor(q, letter, correct):
    v = str(q["options"][letter]).strip()
    t = (q.get("text") or "").lower()
    if GARBAGE.search(v):
        return True
    if "alternative a" in v.lower() or "alternative b" in v.lower():
        return True
    if ("eternal city" in t or "seven hills" in t) and letter != q["answer"]:
        if re.search(r"\b(nowshera|mardan|lahore|karachi|islamabad)\b", v, re.I):
            return True
    if "currency of" in t and letter != q["answer"]:
        if not re.search(r"(dollar|peso|euro|franc|rupee|yen|lira|dirham|dinar|pound|rial|won|lempira|bolivar)", v, re.I):
            if v and v[0:1].isupper() and len(v.split()) <= 3:
                return True
    return not _same_type_family(_type_of(correct), _type_of(v))


def fix_distractors(q):
    """Return True if options were changed."""
    if not needs_fix(q):
        return False
    opts = dict(q["options"])
    ans = q["answer"]
    correct = str(opts[ans]).strip()
    pool = _pool_for_question(q)
    used = {correct.lower()}
    pi = 0
    changed = False
    for L in LETTERS:
        if L == ans:
            continue
        cur = str(opts[L]).strip()
        if _bad_distractor(q, L, correct):
            cand = None
            while pi < len(pool):
                if pool[pi].lower() not in used:
                    cand = pool[pi]
                    pi += 1
                    break
                pi += 1
            if cand:
                opts[L] = cand
                used.add(cand.lower())
                changed = True
        q["options"] = opts
    ensure_unique_options(q)
    return changed


def ensure_unique_options(q):
    opts = dict(q["options"])
    ans = q["answer"]
    seen = {str(opts[ans]).strip().lower()}
    extras = [
        "Euro", "Franc", "Yen", "Dinar", "Rupee", "Peso", "Dollar", "Lira",
        "Riyal", "Ringgit", "Option X",
    ]
    ei = 0
    changed = False
    for L in LETTERS:
        v = str(opts[L]).strip()
        k = v.lower()
        if k in seen and L != ans:
            while ei < len(extras) and extras[ei].lower() in seen:
                ei += 1
            nv = extras[ei] if ei < len(extras) else f"Distractor {L}"
            ei += 1
            opts[L] = nv
            seen.add(nv.lower())
            changed = True
        else:
            seen.add(k)
    if changed:
        q["options"] = opts
    return changed