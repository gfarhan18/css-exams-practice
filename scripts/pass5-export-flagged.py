#!/usr/bin/env python3
"""Export pool-flagged MCQs for pass5 hand-rewrite (JSON lines)."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pass5_pool_detect import (  # noqa: E402
    build_correct_index,
    load_subpoint_map,
    pool_hits_for_question,
)


def id_to_batch(qid):
    for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items", []):
            if it["id"] == qid:
                return os.path.basename(path)
    return None


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    end = int(sys.argv[2]) if len(sys.argv) > 2 else 6346
    qs = json.load(open(BANK, encoding="utf-8"))["questions"]
    sub_map = load_subpoint_map(qs)
    idx = build_correct_index(qs, sub_map)
    for q in qs:
        if not (start <= q["id"] <= end):
            continue
        hits = pool_hits_for_question(q, sub_map, idx)
        if len(hits) < 2:
            continue
        o = q["options"]
        row = {
            "id": q["id"],
            "batchFile": id_to_batch(q["id"]),
            "subpoint": sub_map[q["id"]],
            "text": q["text"],
            "answer": q["answer"],
            "correct": o[q["answer"]],
            "options": dict(o),
            "poolHits": hits,
        }
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()