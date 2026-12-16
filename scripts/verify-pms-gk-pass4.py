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
POOL_WHITELIST = os.path.join(PASS4, "pool-distractor-whitelist.json")

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pass5_pool_detect import (  # noqa: E402
    build_correct_index,
    definition_overlap_wrong,
    load_subpoint_map,
    pool_hits_for_question,
)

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


def load_pool_whitelist():
    if not os.path.isfile(POOL_WHITELIST):
        return {}
    doc = json.load(open(POOL_WHITELIST, encoding="utf-8"))
    return {k: v for k, v in doc.items() if not str(k).startswith("_")}


def load_pass4_ids():
    ids = set()
    for path in glob.glob(os.path.join(PASS4, "batch-*.json")):
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items", []):
            ids.add(it["id"])
    return ids


def main():
    wl = load_whitelist()
    pool_wl = load_pool_whitelist()
    if len(pool_wl) >= 150:
        print(f"ERROR: pool whitelist has {len(pool_wl)} entries (max 149)")
        sys.exit(1)
    p4 = load_pass4_ids()
    qs = json.load(open(BANK, encoding="utf-8"))["questions"]
    sub_map = load_subpoint_map(qs)
    correct_index = build_correct_index(qs, sub_map)
    errs = []
    type_flags = []
    pool_flags = []
    double_correct = []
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
        hits = pool_hits_for_question(q, sub_map, correct_index)
        if len(hits) >= 2 and str(qid) not in pool_wl:
            pool_flags.append((qid, len(hits), hits))
        dup_letters = definition_overlap_wrong(q)
        correct_low = ans.strip().lower()
        for L in "ABCD":
            if L == q["answer"]:
                continue
            if q["options"][L].strip().lower() == correct_low:
                dup_letters.append(L)
        if dup_letters:
            double_correct.append((qid, sorted(set(dup_letters))))

    pool_flagged_total = sum(
        1
        for q in qs
        if len(pool_hits_for_question(q, sub_map, correct_index)) >= 2
    )
    print("=== Pass4 verification ===")
    print(f"Pass4 batch items: {len(p4)} / 6346")
    print(f"Hard errors: {len(errs)}")
    print(f"Type mismatch (unwhitelisted): {len(type_flags)}")
    print(f"Pool distractors (flagged total): {pool_flagged_total}")
    print(f"Pool distractors (unwhitelisted): {len(pool_flags)}")
    print(f"Pool whitelist size: {len(pool_wl)}")
    print(f"Double-correct / definition overlap: {len(double_correct)}")
    if errs:
        for e in errs[:30]:
            print(" ", e)
    if type_flags:
        for row in type_flags[:25]:
            print(f"  Q{row[0]} {row[1]}: ans={row[2]!r} wrong={row[3]!r}")
        if len(type_flags) > 25:
            print(f"  ... and {len(type_flags) - 25} more")
    if pool_flags:
        for row in pool_flags[:15]:
            print(f"  Q{row[0]} pool_hits={row[1]} e.g. {row[2][0]}")
        if len(pool_flags) > 15:
            print(f"  ... and {len(pool_flags) - 15} more pool flags")
    if double_correct:
        for row in double_correct[:20]:
            print(f"  Q{row[0]} letters={row[1]}")
        if len(double_correct) > 20:
            print(f"  ... and {len(double_correct) - 20} more double-correct")
    if errs or type_flags or pool_flags or double_correct:
        sys.exit(1)
    print("OK — pass4 complete and clean.")
    sys.exit(0)


if __name__ == "__main__":
    main()