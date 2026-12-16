#!/usr/bin/env python3
"""Heuristic distractor quality report (placeholders, duplicates, type mismatch)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")

PLACEHOLDER = re.compile(r"^Option [A-D]$", re.I)
ALT = re.compile(r"alternative [a-c]", re.I)
GARBAGE = re.compile(
    r"(photosynthesis|customs moratorium|quaid-e-azam(?! solar)|calcium hypochlorite|sinoatrial|"
    r"\bqubit\b|spree|volodymyr zelensky|mount everest|tangshan|switzerland of pakistan)",
    re.I,
)


def digit_density(s):
    if not s:
        return 0.0
    digs = sum(1 for c in s if c.isdigit())
    return digs / max(len(s), 1)


def main():
    qs = json.load(open(BANK, encoding="utf-8"))["questions"]
    ph = dup = severe = alt = soft = 0
    flagged = []
    for q in qs:
        o = q["options"]
        vals = [str(o[L]).strip() for L in "ABCD"]
        qid = q["id"]
        bad = []
        if len({v.lower() for v in vals}) != 4:
            dup += 1
            bad.append("duplicate")
        for v in vals:
            if PLACEHOLDER.match(v):
                ph += 1
                bad.append("placeholder")
                break
        if any(ALT.search(v) for v in vals):
            alt += 1
            bad.append("alternative-placeholder")
        ans = o[q["answer"]].strip()
        has_num_ans = bool(re.search(r"\d", ans))
        for L in "ABCD":
            if L == q["answer"]:
                continue
            w = o[L].strip()
            if GARBAGE.search(w):
                severe += 1
                bad.append(f"garbage-{L}")
                break
            has_num_w = bool(re.search(r"\d", w))
            if has_num_ans and not has_num_w and len(w) > 12 and not re.search(r"\b(none|all of|not applicable)\b", w, re.I):
                soft += 1
                bad.append(f"soft-numeric-{L}")
        if bad:
            flagged.append((qid, bad, q["text"][:70]))
    hard = ph + dup + alt + severe
    print("=== Distractor heuristic report ===")
    print(f"Questions with any flag: {len(flagged)} (soft numeric heuristic: {soft})")
    print(f"  HARD (must be zero): placeholders={ph} duplicates={dup} alternative={alt} garbage={severe} → total {hard}")
    if flagged[:15]:
        print("\nSample flags:")
        for row in flagged[:15]:
            print(f"  Q{row[0]}: {row[1]} — {row[2]}")
    return hard


if __name__ == "__main__":
    n = main()
    sys.exit(0 if n == 0 else 1)