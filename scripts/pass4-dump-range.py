#!/usr/bin/env python3
"""Read-only: dump MCQs in an ID range for pass4 authoring (no generation)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")


def main():
    if len(sys.argv) != 3:
        print("usage: pass4-dump-range.py START END", file=sys.stderr)
        sys.exit(1)
    a, b = int(sys.argv[1]), int(sys.argv[2])
    qs = json.load(open(BANK, encoding="utf-8"))["questions"]
    for q in qs:
        if a <= q["id"] <= b:
            print(
                json.dumps(
                    {
                        "id": q["id"],
                        "text": q["text"],
                        "answer": q["answer"],
                        "correct": q["options"][q["answer"]],
                        "options": q["options"],
                        "syllabus": f"{q.get('syllabusSection')}.{q.get('syllabusSubPoint')}",
                    },
                    ensure_ascii=False,
                )
            )


if __name__ == "__main__":
    main()