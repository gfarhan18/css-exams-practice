#!/usr/bin/env python3
"""Build applied-fixes/fix-rem-NNN.json from work-chunks-remaining/rem-NNN.json."""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REM = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/work-chunks-remaining")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/applied-fixes")

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pass5_hand_fix_builder import build_options, validate_item  # noqa: E402
from pass5_pool_detect import (  # noqa: E402
    build_correct_index,
    load_questions,
    load_subpoint_map,
)

spec = importlib.util.spec_from_file_location(
    "verify_pms_gk_pass4", os.path.join(HERE, "scripts/verify-pms-gk-pass4.py")
)
_vp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(_vp)
type_mismatch = _vp.type_mismatch


def validate_full(q, sub_map, idx) -> list[str]:
    errs = validate_item(q, sub_map, idx)
    ans = q["options"][q["answer"]]
    for letter in "ABCD":
        if letter != q["answer"] and type_mismatch(ans, q["options"][letter]):
            errs.append(f"type_{letter}")
    return errs


def build_chunk(rem_n: int) -> tuple[int, list[dict]]:
    path = os.path.join(REM, f"rem-{rem_n:03d}.json")
    doc = json.load(open(path, encoding="utf-8"))
    bank = {q["id"]: q for q in load_questions()}
    qs = load_questions()
    sub = load_subpoint_map(qs)
    idx = build_correct_index(qs, sub)
    out_items = []
    for item in doc["items"]:
        qid = item["id"]
        opts = build_options(item)
        if opts is None:
            raise SystemExit(f"Q{qid}: no replacement")
        ans = bank[qid]["answer"]
        if opts[ans] != bank[qid]["options"][ans]:
            raise SystemExit(f"Q{qid}: correct option changed")
        q = dict(bank[qid])
        q["options"] = opts
        sm = dict(sub)
        sm[qid] = item["subpoint"]
        errs = validate_full(q, sm, idx)
        if errs:
            raise SystemExit(f"Q{qid}: {errs}")
        out_items.append({"id": qid, "options": opts})
    return doc["chunk"], out_items


def main():
    chunks = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else list(range(1, 11))
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for rem_n in chunks:
        chunk_no, items = build_chunk(rem_n)
        out_path = os.path.join(OUT, f"fix-rem-{rem_n:03d}.json")
        json.dump(
            {"chunk": chunk_no, "items": items},
            open(out_path, "w", encoding="utf-8"),
            ensure_ascii=False,
            indent=2,
        )
        print(f"fix-rem-{rem_n:03d}: {len(items)} items")
        total += len(items)
    print(f"TOTAL {total}")


if __name__ == "__main__":
    main()