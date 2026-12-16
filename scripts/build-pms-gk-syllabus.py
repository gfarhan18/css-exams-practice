#!/usr/bin/env python3
"""
Classify all PMS GK MCQs to PPSC syllabus, build per-section data + index, update main bank.
Run from repo root: python3 scripts/build-pms-gk-syllabus.py
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

from pms_gk_syllabus_def import SYLLABUS  # noqa: E402
from pms_gk_explanations import rewrite_explanation  # noqa: E402
from pms_gk_distractor_fix import fix_distractors, needs_fix, ensure_unique_options  # noqa: E402

BANK_PATH = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
OUT_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus")
MANUAL_MAP_PATH = os.path.join(OUT_DIR, "manual-map.json")
PASS4_COMBINED = os.path.join(OUT_DIR, "pass4", "pass4-combined.json")
SET_SIZE = 25
STATS_PATH = os.path.join(HERE, "scripts/pms-gk-syllabus-build-stats.json")


def chunks(ids, size):
    return [ids[i : i + size] for i in range(0, len(ids), size)]


def main():
    doc = json.load(open(BANK_PATH, encoding="utf-8"))
    qs = doc["questions"]
    if len(qs) != 6346:
        sys.exit(f"expected 6346 questions, got {len(qs)}")

    old_map = {(q["id"]): (q.get("syllabusSection"), q.get("syllabusSubPoint")) for q in qs}
    try:
        raw = subprocess.run(
            ["git", "show", "origin/main:data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json"],
            capture_output=True,
            text=True,
            cwd=HERE,
            timeout=60,
        )
        if raw.returncode == 0:
            main_qs = json.loads(raw.stdout)["questions"]
            old_map = {q["id"]: (q.get("syllabusSection"), q.get("syllabusSubPoint")) for q in main_qs}
    except Exception:
        pass
    moved = 0
    expl_rewrites = 0
    distractor_fixes = 0
    before_after_examples = []

    by_sec_sub = {}
    id_to_q = {}
    counts = {}

    use_pass4 = False
    mmap = {}
    opt_overrides = {}
    pass4_expl = {}
    if os.path.isfile(PASS4_COMBINED):
        p4 = json.load(open(PASS4_COMBINED, encoding="utf-8"))
        if len(p4.get("map", {})) == 6346:
            mmap = {int(k): v for k, v in p4["map"].items()}
            opt_overrides = {int(k): v for k, v in p4.get("options", {}).items()}
            pass4_expl = {int(k): v for k, v in p4.get("explanations", {}).items()}
            use_pass4 = True
    if not use_pass4:
        if not os.path.isfile(MANUAL_MAP_PATH):
            sys.exit(f"missing {MANUAL_MAP_PATH} — run merge-manual-maps.py first")
        mdoc = json.load(open(MANUAL_MAP_PATH, encoding="utf-8"))
        mmap = {int(k): v for k, v in mdoc["map"].items()}
        opt_overrides = {int(k): v for k, v in mdoc.get("optionOverrides", {}).items()}
        if len(mmap) != 6346:
            sys.exit(f"manual-map has {len(mmap)} entries, need 6346")

    for q in qs:
        code = mmap.get(q["id"])
        if not code:
            sys.exit(f"manual-map missing id {q['id']}")
        sec, sub = code.split(".", 1)
        if sub == "xif":
            sub = "xi"
        prev = old_map.get(q["id"])
        if prev and (prev[0], prev[1]) != (sec, sub):
            moved += 1
            if len(before_after_examples) < 40 and prev != (sec, sub):
                before_after_examples.append(
                    {
                        "id": q["id"],
                        "text": q["text"][:80],
                        "from": f"{prev[0]}.{prev[1]}" if prev[0] else "?",
                        "to": f"{sec}.{sub}",
                    }
                )
        q["syllabusSection"] = sec
        q["syllabusSubPoint"] = sub

        if use_pass4:
            if q["id"] in opt_overrides:
                q["options"] = dict(opt_overrides[q["id"]])
            if q["id"] in pass4_expl:
                q["explanation"] = pass4_expl[q["id"]]
            elif not (q.get("explanation") or "").strip().startswith("Correct answer:"):
                new_exp, ch = rewrite_explanation(q)
                q["explanation"] = new_exp
                if ch:
                    expl_rewrites += 1
        else:
            if fix_distractors(q) or needs_fix(q):
                if needs_fix(q):
                    fix_distractors(q)
                distractor_fixes += 1
            if q["id"] in opt_overrides:
                for L, val in opt_overrides[q["id"]].items():
                    if L in "ABCD":
                        q["options"][L] = val
            ensure_unique_options(q)
            old_exp = q.get("explanation", "")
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
        sec_all_ids = sorted(sec_all_ids)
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
    js_path = os.path.join(HERE, "js/pms-gk-syllabus-data.js")
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("// AUTO-GENERATED by scripts/build-pms-gk-syllabus.py\n")
        f.write("window.PMS_GK_SYLLABUS = ")
        json.dump(index, f, ensure_ascii=False, indent=1)
        f.write(";\n")

    axi = counts.get("a.xi", 0)
    stats = {
        "moved_from_prev_classification": moved,
        "explanations_rewritten": expl_rewrites,
        "distractor_sets_fixed": distractor_fixes,
        "a_xi_count": axi,
        "counts": counts,
        "sample_reclassifications": before_after_examples[:10],
        "moved_vs_production_main": moved,
    }
    with open(STATS_PATH, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    print(f"Classified 6346 MCQs · moved vs prior tags: {moved} · a.xi: {axi}")
    print(f"Explanations rewritten: {expl_rewrites} · Distractor fixes: {distractor_fixes}")
    if axi > 1500:
        print(f"WARNING: a.xi still {axi} (>1500 target)")
    print("\nCounts per section.sub:")
    for k in sorted(counts.keys()):
        print(f"  {k}: {counts[k]}")


if __name__ == "__main__":
    main()