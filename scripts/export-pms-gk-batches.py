#!/usr/bin/env python3
"""Export PMS GK questions into batches of 100 for manual classification."""
import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/batches")
SIZE = 100


def main():
    doc = json.load(open(BANK, encoding="utf-8"))
    qs = doc["questions"]
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for i in range(0, len(qs), SIZE):
        n += 1
        part = qs[i : i + SIZE]
        slim = []
        for q in part:
            slim.append(
                {
                    "id": q["id"],
                    "text": q["text"],
                    "options": q["options"],
                    "answer": q["answer"],
                    "category": q.get("category", ""),
                    "section": q.get("section", ""),
                    "syllabusSection": q.get("syllabusSection"),
                    "syllabusSubPoint": q.get("syllabusSubPoint"),
                    "explanation": (q.get("explanation") or "")[:200],
                }
            )
        path = os.path.join(OUT, f"batch-{n:03d}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"batch": n, "ids": [q["id"] for q in slim], "questions": slim}, f, ensure_ascii=False, indent=1)
    print(f"Wrote {n} batches to {OUT}")


if __name__ == "__main__":
    main()