#!/usr/bin/env python3
"""
Build PMS GK syllabus sections from the main bank plus hand-written pass4 batches.

Pass4 batches supply the syllabus sub-point and the four options. This script
only reads, checks, and merges. It does not invent distractors.

Run from repo root: python3 scripts/build-pms-gk-syllabus.py
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

from pms_gk_syllabus_def import SYLLABUS  # noqa: E402
from pms_gk_explanations import rewrite_explanation  # noqa: E402

BANK_PATH = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
OUT_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus")
PASS4_DIR = os.path.join(OUT_DIR, "pass4")
MANUAL_MAP_PATH = os.path.join(OUT_DIR, "manual-map.json")
PASS4_COMBINED = os.path.join(OUT_DIR, "pass4", "pass4-combined.json")
SET_SIZE = 25
STATS_PATH = os.path.join(HERE, "scripts/pms-gk-syllabus-build-stats.json")
LETTERS = "ABCD"


def chunks(ids, size):
    return [ids[i : i + size] for i in range(0, len(ids), size)]


def valid_codes():
    codes = set()
    for sec, meta in SYLLABUS.items():
        for sp in meta["subs"]:
            codes.add(f"{sec}.{sp}")
    return codes


def load_pass4():
    paths = sorted(glob.glob(os.path.join(PASS4_DIR, "batch-*.json")))
    if not paths:
        sys.exit(f"no pass4 batches in {PASS4_DIR}")
    items = {}
    for path in paths:
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items") or []:
            qid = int(it["id"])
            if qid in items:
                sys.exit(f"duplicate id {qid} in {path}")
            items[qid] = it
    return items


def main():
    doc = json.load(open(BANK_PATH, encoding="utf-8"))
    qs = doc["questions"]
    if len(qs) != 6346:
        sys.exit(f"expected 6346 questions, got {len(qs)}")

    hand = load_pass4()
    if len(hand) != 6346:
        sys.exit(f"pass4 has {len(hand)} items, need 6346")
    codes = valid_codes()

    moved = 0
    expl_rewrites = 0
    option_rewrites = 0
    before_after_examples = []
    by_sec_sub = {}
    id_to_q = {}
    counts = {}
    new_map = {}

    for q in qs:
        it = hand.get(q["id"])
        if not it:
            sys.exit(f"pass4 missing id {q['id']}")
        code = str(it.get("subPoint") or "").strip()
        if code not in codes:
            sys.exit(f"id {q['id']}: invalid subPoint {code!r}")
        sec, sub = code.split(".", 1)
        prev = (q.get("syllabusSection"), q.get("syllabusSubPoint"))
        if prev != (sec, sub):
            moved += 1
            if len(before_after_examples) < 40:
                before_after_examples.append(
                    {
                        "id": q["id"],
                        "text": q["text"][:80],
                        "from": f"{prev[0]}.{prev[1]}" if prev[0] else "?",
                        "to": code,
                    }
                )
        q["syllabusSection"] = sec
        q["syllabusSubPoint"] = sub
        new_map[str(q["id"])] = code

        opts = it.get("options") or {}
        if sorted(opts.keys()) != list(LETTERS):
            sys.exit(f"id {q['id']}: options must be A B C D")
        letter = q["answer"]
        if letter not in LETTERS:
            sys.exit(f"id {q['id']}: bad answer letter")
        old_ans = str(q["options"][letter]).strip()
        new_ans = str(opts[letter]).strip()
        if new_ans != old_ans:
            sys.exit(
                f"id {q['id']}: answer text changed from {old_ans!r} to {new_ans!r}"
            )
        new_opts = {L: str(opts[L]).strip() for L in LETTERS}
        if len({v.casefold() for v in new_opts.values()}) != 4:
            sys.exit(f"id {q['id']}: options not unique")
        if new_opts != {L: str(q["options"][L]).strip() for L in LETTERS}:
            option_rewrites += 1
        q["options"] = new_opts

        new_exp, ch = rewrite_explanation(q)
        q["explanation"] = new_exp
        if ch:
            expl_rewrites += 1

        if not isinstance(q.get("sources"), list):
            q["sources"] = [q["sources"]] if q.get("sources") else ["PMS GK PDF"]

        id_to_q[q["id"]] = q
        key = f"{sec}.{sub}"
        counts[key] = counts.get(key, 0) + 1
        by_sec_sub.setdefault(sec, {}).setdefault(sub, []).append(q["id"])

    os.makedirs(OUT_DIR, exist_ok=True)

    index = {
        "id": "pms-gk-syllabus",
        "name": "PMS GK by Syllabus",
        "total": 6346,
        "setSize": SET_SIZE,
        "answerKeyNote": doc.get("answerKeyNote", ""),
        "sections": [],
    }

    for sec_id in sorted(SYLLABUS.keys()):
        sec_meta = SYLLABUS[sec_id]
        sec_entry = {
            "id": sec_id,
            "title": sec_meta["title"],
            "count": sum(len(by_sec_sub.get(sec_id, {}).get(sp, [])) for sp in sec_meta["subs"]),
            "dataUrl": f"data/practice/pms-gk-syllabus/section-{sec_id}.json",
            "subPoints": [],
            "sectionSets": [],
        }
        sec_all_ids = []
        for sp_id, sp_label in sec_meta["subs"].items():
            ids = sorted(by_sec_sub.get(sec_id, {}).get(sp_id, []))
            sec_all_ids.extend(ids)
            packs = []
            for n, part in enumerate(chunks(ids, SET_SIZE), 1):
                pid = f"{sec_id}-{sp_id}-set-{n}"
                packs.append(
                    {
                        "id": pid,
                        "title": f"Set {n}",
                        "label": f"Set {n}",
                        "count": len(part),
                        "questionIds": part,
                    }
                )
            if not ids:
                continue
            sec_entry["subPoints"].append(
                {"id": sp_id, "label": sp_label, "count": len(ids), "packs": packs}
            )
        sec_all_ids = sorted(set(sec_all_ids))
        for n, part in enumerate(chunks(sec_all_ids, SET_SIZE), 1):
            sec_entry["sectionSets"].append(
                {
                    "id": f"{sec_id}-section-set-{n}",
                    "title": f"Section {sec_id.upper()} · Set {n}",
                    "label": f"Set {n}",
                    "count": len(part),
                    "questionIds": part,
                }
            )
        index["sections"].append(sec_entry)
        sec_doc = {
            "section": sec_id,
            "title": sec_meta["title"],
            "count": len(sec_all_ids),
            "questions": [id_to_q[i] for i in sec_all_ids],
        }
        with open(os.path.join(OUT_DIR, f"section-{sec_id}.json"), "w", encoding="utf-8") as f:
            json.dump(sec_doc, f, ensure_ascii=False, indent=1)

    with open(os.path.join(OUT_DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    with open(BANK_PATH, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    with open(MANUAL_MAP_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {"version": 4, "total": 6346, "map": new_map, "optionOverrides": {}},
            f,
            ensure_ascii=False,
            indent=1,
        )
    js_path = os.path.join(HERE, "js/pms-gk-syllabus-data.js")
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("// AUTO-GENERATED by scripts/build-pms-gk-syllabus.py\n")
        f.write("window.PMS_GK_SYLLABUS = ")
        json.dump(index, f, ensure_ascii=False, indent=1)
        f.write(";\n")

    axi = counts.get("a.xi", 0)
    stats = {
        "moved_from_prev_classification": moved,
        "explanations_cleaned": expl_rewrites,
        "option_sets_replaced_from_pass4": option_rewrites,
        "a_xi_count": axi,
        "counts": counts,
        "sample_reclassifications": before_after_examples[:10],
    }
    with open(STATS_PATH, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    print(f"Merged 6346 pass4 items · reclassified vs previous tags: {moved} · a.xi: {axi}")
    print(f"Explanations cleaned: {expl_rewrites} · Option sets written from pass4: {option_rewrites}")
    print("\nCounts per section.sub:")
    for k in sorted(counts.keys()):
        print(f"  {k}: {counts[k]}")


if __name__ == "__main__":
    main()
