#!/usr/bin/env python3
"""Spot-check pool hits and option quality for question ids (reads pass4 batches)."""
import glob
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pass5_pool_detect import (  # noqa: E402
    build_correct_index,
    definition_overlap_wrong,
    load_subpoint_map,
    pool_hits_for_question,
)
_spec = importlib.util.spec_from_file_location(
    "verify_pms_gk_pass4", os.path.join(HERE, "scripts", "verify-pms-gk-pass4.py")
)
_verify = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_verify)
type_mismatch = _verify.type_mismatch


def load_batch_item(qid):
    for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items", []):
            if it["id"] == qid:
                return it
    return None


def main():
    ids = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else None
    if not ids:
        print("usage: pass5-spot-check.py ID [ID ...]", file=sys.stderr)
        sys.exit(1)
    raw = json.load(open(BANK, encoding="utf-8"))["questions"]
    by_id = {q["id"]: q for q in raw}
    sub_map = load_subpoint_map(raw)
    qs = []
    for qid in ids:
        it = load_batch_item(qid)
        if not it:
            print(f"FAIL {qid} missing batch")
            sys.exit(1)
        bq = by_id[qid]
        if it["options"][bq["answer"]] != bq["options"][bq["answer"]]:
            print(f"FAIL {qid} correct option changed")
            sys.exit(1)
        q = dict(bq)
        q["options"] = dict(it["options"])
        if it.get("subpoint"):
            sub_map = dict(sub_map)
            sub_map[qid] = it["subpoint"]
        qs.append(q)
    idx = build_correct_index(raw, sub_map)
    bad = []
    for q in qs:
        hits = pool_hits_for_question(q, sub_map, idx)
        vals = [q["options"][L] for L in "ABCD"]
        if len({v.lower() for v in vals}) < 4:
            bad.append((q["id"], "duplicate"))
        if len(hits) >= 2:
            bad.append((q["id"], f"pool={len(hits)}"))
        ans = q["options"][q["answer"]]
        for L in "ABCD":
            if L == q["answer"]:
                continue
            if type_mismatch(ans, q["options"][L]):
                bad.append((q["id"], f"type_{L}"))
        ov = definition_overlap_wrong(q)
        if ov:
            bad.append((q["id"], f"overlap={ov}"))
    if bad:
        for row in bad:
            print("FAIL", row)
        sys.exit(1)
    print(f"OK {len(ids)} ids")
    sys.exit(0)


if __name__ == "__main__":
    main()