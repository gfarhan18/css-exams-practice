#!/usr/bin/env python3
"""Rebuild work chunks for MCQs still failing the pool detector."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/work-chunks-remaining")
CHUNK = 100

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pass5_pool_detect import (  # noqa: E402
    build_correct_index,
    load_subpoint_map,
    pool_flagged_ids,
    pool_hits_for_question,
)


def id_to_batch(qid):
    for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
        for it in json.load(open(path, encoding="utf-8")).get("items", []):
            if it["id"] == qid:
                return os.path.basename(path)
    return None


def main():
    qs = json.load(open(BANK, encoding="utf-8"))["questions"]
    sub_map = load_subpoint_map(qs)
    flagged = sorted(pool_flagged_ids(qs, sub_map).keys())
    by_id = {q["id"]: q for q in qs}
    idx = build_correct_index(qs, sub_map)
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for i in range(0, len(flagged), CHUNK):
        ids = flagged[i : i + CHUNK]
        items = []
        for qid in ids:
            q = by_id[qid]
            o = q["options"]
            items.append(
                {
                    "id": qid,
                    "batchFile": id_to_batch(qid),
                    "subpoint": sub_map[qid],
                    "text": q["text"],
                    "answer": q["answer"],
                    "correct": o[q["answer"]],
                    "options": dict(o),
                    "poolHits": pool_hits_for_question(q, sub_map, idx),
                }
            )
        n += 1
        path = os.path.join(OUT, f"rem-{n:03d}.json")
        json.dump({"chunk": n, "ids": ids, "items": items}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump({"flagged": len(flagged), "chunks": n}, open(os.path.join(OUT, "meta.json"), "w"), indent=2)
    print(len(flagged), "items in", n, "chunks")


if __name__ == "__main__":
    main()