#!/usr/bin/env python3
"""Verify pass4 batch files: valid subpoints, bank answer match, distractor type consistency."""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pms_gk_syllabus_def import SYLLABUS  # noqa: E402

PLACEHOLDER = re.compile(r"^Option [A-D]$", re.I)
INVALID_SUBPOINT = "a.xif"


def valid_subpoint(code):
    if code == INVALID_SUBPOINT:
        return False
    if code.count(".") != 1:
        return False
    sec, sub = code.split(".", 1)
    return sec in SYLLABUS and sub in SYLLABUS[sec]["subs"]


def has_digit(s):
    return bool(re.search(r"\d", s or ""))


def type_mismatch(ans_text, wrong_text):
    ad, wd = has_digit(ans_text), has_digit(wrong_text)
    if ad != wd:
        return True
    al, wl = len(ans_text or ""), len(wrong_text or "")
    if al > 8 and wl > 8 and not ad:
        ratio = max(al, wl) / max(min(al, wl), 1)
        if ratio > 4:
            return True
    return False


def main():
    bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    paths = sorted(glob.glob(os.path.join(PASS4, "batch-*.json")))
    if not paths:
        sys.exit("no pass4 batch files")

    by_batch = {}
    total = 0
    for path in paths:
        base = os.path.basename(path)
        doc = json.load(open(path, encoding="utf-8"))
        flags = []
        for it in doc.get("items", []):
            total += 1
            qid = it["id"]
            bq = bank[qid]
            sp = it.get("subpoint", "")
            if not valid_subpoint(sp):
                flags.append((qid, "subpoint", sp))
            opts = it.get("options") or {}
            if sorted(opts.keys()) != list("ABCD"):
                flags.append((qid, "options-keys", sorted(opts.keys())))
                continue
            ans_letter = bq["answer"]
            bank_ans = bq["options"][ans_letter]
            if opts[ans_letter] != bank_ans:
                flags.append((qid, "answer-changed", opts[ans_letter][:40]))
            for L in "ABCD":
                v = str(opts[L]).strip()
                if PLACEHOLDER.match(v):
                    flags.append((qid, f"placeholder-{L}", v))
            ans_text = opts[ans_letter]
            for L in "ABCD":
                if L == ans_letter:
                    continue
                w = opts[L]
                if type_mismatch(ans_text, w):
                    flags.append((qid, f"type-{L}", w[:50]))
        if flags:
            by_batch[base] = flags

    print("=== pass4 verify all types ===")
    print(f"Batches: {len(paths)}  items: {total}")
    nflag = sum(len(v) for v in by_batch.values())
    print(f"Flagged issues: {nflag} in {len(by_batch)} batch files")
    for base in sorted(by_batch.keys()):
        flags = by_batch[base]
        print(f"\n{base} ({len(flags)} flags):")
        for row in flags[:40]:
            print(f"  Q{row[0]} {row[1]}: {row[2]!r}")
        if len(flags) > 40:
            print(f"  ... and {len(flags) - 40} more")

    if by_batch:
        sys.exit(1)
    print("OK — all pass4 batches clean.")
    sys.exit(0)


if __name__ == "__main__":
    main()