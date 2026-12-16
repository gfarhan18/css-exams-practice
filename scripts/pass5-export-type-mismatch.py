#!/usr/bin/env python3
"""Export MCQs whose pass4 batch options fail type-match verification."""
import glob
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")

_spec = importlib.util.spec_from_file_location(
    "verify_pms_gk_pass4", os.path.join(HERE, "scripts", "verify-pms-gk-pass4.py")
)
_v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v)


def main():
    bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
    sys.path.insert(0, os.path.join(HERE, "scripts"))
    from pass5_pool_detect import load_subpoint_map, pool_hits_for_question, build_correct_index

    sub_map = load_subpoint_map(list(bank.values()))
    idx = build_correct_index(list(bank.values()), sub_map)
    rows = []
    for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
        for it in json.load(open(path, encoding="utf-8"))["items"]:
            qid = it["id"]
            bq = bank[qid]
            ans = bq["options"][bq["answer"]]
            opts = it["options"]
            bad_letters = []
            for L in "ABCD":
                if L == bq["answer"]:
                    continue
                if _v.type_mismatch(ans, opts[L]):
                    bad_letters.append(L)
            if not bad_letters:
                continue
            rows.append(
                {
                    "id": qid,
                    "batchFile": os.path.basename(path),
                    "subpoint": it.get("subpoint", sub_map[qid]),
                    "text": bq["text"],
                    "answer": bq["answer"],
                    "correct": ans,
                    "options": dict(opts),
                    "badLetters": bad_letters,
                }
            )
    out = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/type-mismatch-export.json")
    json.dump({"count": len(rows), "items": rows}, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(len(rows), "->", out)


if __name__ == "__main__":
    main()