#!/usr/bin/env python3
"""Verify pass4 batches: subpoints, bank answer lock, digit/type consistency."""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
WL = os.path.join(PASS4, "type-mismatch-whitelist.json")

FORBIDDEN_SUB = {"a.xif"}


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


def load_whitelist():
    if not os.path.isfile(WL):
        return {}
    return json.load(open(WL, encoding="utf-8"))


def verify_file(path, bank, wl):
    doc = json.load(open(path, encoding="utf-8"))
    batch = doc.get("batch")
    flags = []
    for it in doc.get("items", []):
        qid = it["id"]
        sp = it.get("subpoint", "")
        if sp in FORBIDDEN_SUB:
            flags.append((batch, qid, "subpoint", sp))
        bq = bank[qid]
        ans = bq["answer"]
        opts = it["options"]
        if opts[ans] != bq["options"][ans]:
            flags.append(
                (
                    batch,
                    qid,
                    "correct-changed",
                    f"bank {bq['options'][ans]!r} batch {opts[ans]!r}",
                )
            )
        correct = opts[ans]
        ds = [has_digit(opts[L]) for L in "ABCD"]
        if any(ds) != all(ds):
            flags.append((batch, qid, "digit-mix", str(ds)))
        vals = [str(opts[L]).strip().lower() for L in "ABCD"]
        if len(set(vals)) < 4:
            flags.append((batch, qid, "duplicate-options", vals))
        for L in "ABCD":
            if L == ans:
                continue
            w = opts[L]
            key = f"{qid}:{L}"
            if str(qid) in wl or key in wl:
                continue
            if type_mismatch(correct, w):
                flags.append(
                    (
                        batch,
                        qid,
                        f"type-{L}",
                        f"ans={correct[:60]!r} wrong={w[:60]!r}",
                    )
                )
    return flags


def main():
    bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    wl = load_whitelist()
    targets = []
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            if arg.isdigit():
                targets.append(int(arg))
            else:
                sys.exit("usage: pass4-verify-all-types.py [batch_num ...]")
    else:
        for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
            doc = json.load(open(path, encoding="utf-8"))
            if doc.get("batch"):
                targets.append(doc["batch"])

    all_flags = []
    by_batch = {}
    for bn in sorted(set(targets)):
        path = os.path.join(PASS4, f"batch-{bn:03d}.json")
        if not os.path.isfile(path):
            sys.exit(f"missing {path}")
        flags = verify_file(path, bank, wl)
        by_batch[bn] = flags
        all_flags.extend(flags)

    print("=== pass4-verify-all-types ===")
    for bn in sorted(by_batch):
        print(f"  batch {bn:03d}: {len(by_batch[bn])} flags")
    print(f"Total flags: {len(all_flags)}")
    for row in all_flags[:40]:
        print(" ", row)
    if len(all_flags) > 40:
        print(f"  ... and {len(all_flags) - 40} more")
    sys.exit(1 if all_flags else 0)


if __name__ == "__main__":
    main()