#!/usr/bin/env python3
"""Strict pass4 verification: type match, no placeholders, all IDs in pass4 batches."""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
WHITELIST = os.path.join(PASS4, "type-mismatch-whitelist.json")

PLACEHOLDER = re.compile(r"^Option [A-D]$", re.I)


def has_digit(s):
    return bool(re.search(r"\d", s or ""))


def type_mismatch(ans_text, wrong_text):
    ad, wd = has_digit(ans_text), has_digit(wrong_text)
    if ad != wd:
        return True
    al, wl = len(ans_text or ""), len(wrong_text or "")
    if al > 8 and wl > 8 and ad == wd == False:  # noqa: E712
        ratio = max(al, wl) / max(min(al, wl), 1)
        if ratio > 4:
            return True
    return False


def load_whitelist():
    if not os.path.isfile(WHITELIST):
        return {}
    return json.load(open(WHITELIST, encoding="utf-8"))


def load_pass4_ids():
    ids = set()
    for path in glob.glob(os.path.join(PASS4, "batch-*.json")):
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items", []):
            ids.add(it["id"])
    return ids


def main():
    wl = load_whitelist()
    p4 = load_pass4_ids()
    qs = json.load(open(BANK, encoding="utf-8"))["questions"]
    errs = []
    type_flags = []
    for q in qs:
        qid = q["id"]
        if qid not in p4:
            errs.append(f"Q{qid}: missing from pass4 batches")
            continue
        o = q["options"]
        vals = [str(o[L]).strip() for L in "ABCD"]
        if len({v.lower() for v in vals}) != 4:
            errs.append(f"Q{qid}: duplicate options")
        for v in vals:
            if PLACEHOLDER.match(v):
                errs.append(f"Q{qid}: placeholder {v}")
        ans = o[q["answer"]]
        for L in "ABCD":
            if L == q["answer"]:
                continue
            w = o[L]
            if type_mismatch(ans, w):
                key = str(qid)
                if key not in wl and f"{key}:{L}" not in wl:
                    type_flags.append((qid, L, ans[:50], w[:50]))
    print("=== Pass4 verification ===")
    print(f"Pass4 batch items: {len(p4)} / 6346")
    print(f"Hard errors: {len(errs)}")
    print(f"Type mismatch (unwhitelisted): {len(type_flags)}")
    if errs:
        for e in errs[:30]:
            print(" ", e)
    if type_flags:
        for row in type_flags[:25]:
            print(f"  Q{row[0]} {row[1]}: ans={row[2]!r} wrong={row[3]!r}")
        if len(type_flags) > 25:
            print(f"  ... and {len(type_flags) - 25} more")
    if errs or type_flags:
        sys.exit(1)
    print("OK — pass4 complete and clean.")
    sys.exit(0)


if __name__ == "__main__":
    main()