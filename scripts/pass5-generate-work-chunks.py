#!/usr/bin/env python3
"""Build ~100-item work chunks of pool-flagged MCQs for pass5 rewrites."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/work-chunks")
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
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items", []):
            if it["id"] == qid:
                return os.path.basename(path)
    return None


def main():
    qs = json.load(open(BANK, encoding="utf-8"))["questions"]
    by_id = {q["id"]: q for q in qs}
    sub_map = load_subpoint_map(qs)
    flagged = sorted(pool_flagged_ids(qs, sub_map).keys())
    idx = build_correct_index(qs, sub_map)
    os.makedirs(OUT, exist_ok=True)
    n_chunks = 0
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
        n_chunks += 1
        path = os.path.join(OUT, f"chunk-{n_chunks:03d}.json")
        json.dump({"chunk": n_chunks, "ids": ids, "items": items}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    meta = {"flaggedTotal": len(flagged), "chunkSize": CHUNK, "chunks": n_chunks}
    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=2)
    print(meta)


if __name__ == "__main__":
    main()