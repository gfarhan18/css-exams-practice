#!/usr/bin/env python3
"""Build applied-fixes/fix-type.json from type-mismatch-export.json."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORT = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/type-mismatch-export.json")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/applied-fixes/fix-type.json")
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")

sys.path.insert(0, os.path.join(HERE, "scripts"))
_rem_spec = importlib.util.spec_from_file_location(
    "pass5_build_fix_rem", os.path.join(HERE, "scripts", "pass5-build-fix-rem.py")
)
_rem = importlib.util.module_from_spec(_rem_spec)
_rem_spec.loader.exec_module(_rem)
pick_replacement = _rem.pick_replacement
semantic_type_mismatch = _rem.semantic_type_mismatch
from pass5_hand_fix_builder import MANUAL, wrong_ok  # noqa: E402
from pass5_pool_detect import (  # noqa: E402
    build_correct_index,
    definition_overlap_wrong,
    load_subpoint_map,
    pool_hits_for_question,
)

_spec = importlib.util.spec_from_file_location(
    "verify_pms_gk_pass4", os.path.join(HERE, "scripts", "verify-pms-gk-pass4.py")
)
_v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v)
type_mismatch = _v.type_mismatch


def build_options_for_type_item(item: dict) -> dict[str, str] | None:
    qid = item["id"]
    opts = dict(item["options"])
    answer = item["answer"]
    bad = set(item["badLetters"])
    manual = MANUAL.get(qid, {})
    text = item["text"]

    for letter in sorted(bad):
        correct = opts[answer]
        old = opts[letter]
        if letter in manual:
            cand = manual[letter]
            if not type_mismatch(correct, cand) and not semantic_type_mismatch(correct, cand, text):
                opts[letter] = cand
                continue
        if not type_mismatch(correct, old) and not semantic_type_mismatch(correct, old, text):
            continue
        rep = pick_replacement(qid, opts, answer, letter, old, text)
        if rep is None:
            return None
        opts[letter] = rep
    return opts


def validate(q, sub_map, idx, bad_letters: set[str]) -> list[str]:
    errs = []
    vals = [q["options"][L] for L in "ABCD"]
    if len({v.lower() for v in vals}) < 4:
        errs.append("duplicate")
    if len(pool_hits_for_question(q, sub_map, idx)) >= 2:
        errs.append("pool>=2")
    ov = definition_overlap_wrong(q)
    if ov:
        errs.append(f"overlap={ov}")
    ans = q["options"][q["answer"]]
    for L in bad_letters:
        if type_mismatch(ans, q["options"][L]):
            errs.append(f"type_{L}")
        if semantic_type_mismatch(ans, q["options"][L], q["text"]):
            errs.append(f"sem_{L}")
    for L in "ABCD":
        if L == q["answer"]:
            continue
        if not wrong_ok(q["id"], q["options"][L]):
            errs.append(f"badopt_{L}")
    return errs


def main():
    doc = json.load(open(EXPORT, encoding="utf-8"))
    qs_raw = json.load(open(BANK, encoding="utf-8"))["questions"]
    bank = {q["id"]: q for q in qs_raw}
    sub_map = load_subpoint_map(qs_raw)
    idx = build_correct_index(qs_raw, sub_map)
    out_items = []
    failures = []

    for item in doc["items"]:
        qid = item["id"]
        bad = set(item["badLetters"])
        opts = build_options_for_type_item(item)
        if opts is None:
            failures.append((qid, "no_replacement"))
            continue
        ans = bank[qid]["answer"]
        if opts[ans] != bank[qid]["options"][ans]:
            failures.append((qid, "correct_changed"))
            continue
        q = dict(bank[qid])
        q["options"] = opts
        sm = dict(sub_map)
        if item.get("subpoint"):
            sm[qid] = item["subpoint"]
        errs = validate(q, sm, idx, bad)
        if errs:
            failures.append((qid, ",".join(errs)))
            continue
        row = {"id": qid, "options": opts}
        if item.get("subpoint"):
            row["subpoint"] = item["subpoint"]
        out_items.append(row)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"count": len(out_items), "items": out_items}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Wrote {len(out_items)}/{len(doc['items'])} -> {OUT}")
    if failures:
        print(f"FAILURES: {len(failures)}")
        for f in failures[:50]:
            print(" ", f)
        if len(failures) > 50:
            print("  ...")
        sys.exit(1)
    print("ALL OK")


if __name__ == "__main__":
    main()