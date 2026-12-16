#!/usr/bin/env python3
"""Spot-check a pass4 batch file for digit-type mismatch and obvious junk."""
import json
import re
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else None
if not PATH:
    sys.exit("usage: pass4-spotcheck-batch.py batch.json")

GARBAGE = re.compile(
    r"photosynthesis|hypochlorite|sinoatrial|qubit|himalayan|flash memory|"
    r"appalachians|^\s*four\s*$|aditya-l1",
    re.I,
)


def has_digit(s):
    return bool(re.search(r"\d", s or ""))


def main():
    doc = json.load(open(PATH, encoding="utf-8"))
    bad = []
    for it in doc["items"]:
        opts = it["options"]
        ans_letter = None
        for L in "ABCD":
            pass
        # find correct by matching — caller should pass bank; skip
        for L in "ABCD":
            v = opts[L]
            if GARBAGE.search(v):
                bad.append((it["id"], L, "garbage", v[:50]))
        digits = [has_digit(opts[L]) for L in "ABCD"]
        if any(digits) and not all(digits):
            bad.append((it["id"], "?", "digit-mix", str(digits)))
    for b in bad[:50]:
        print(b)
    print(f"flags: {len(bad)} in {PATH}")
    return len(bad)


if __name__ == "__main__":
    sys.exit(0 if main() < 20 else 1)