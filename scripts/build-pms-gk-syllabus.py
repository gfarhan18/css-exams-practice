#!/usr/bin/env python3
"""
Classify all PMS GK MCQs to PPSC syllabus, build per-section data + index, update main bank.
Run from repo root: python3 scripts/build-pms-gk-syllabus.py
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

from classify_pms_gk_syllabus import classify_mcq, spot_fix_overrides  # noqa: E402
from pms_gk_syllabus_def import SYLLABUS, KNOWN_PDF_CONFLICTS  # noqa: E402

BANK_PATH = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
OUT_DIR = os.path.join(HERE, "data/practice/pms-gk-syllabus")
SET_SIZE = 25

BAD_DISTRACTOR = re.compile(
    r"^(himalayan brown bear|high treason|about \d+ million|rs\d|none of these)$",
    re.I,
)


def improve_distractors(q):
    """Replace obvious off-domain distractors without changing the correct answer."""
    opts = dict(q["options"])
    ans = q["answer"]
    correct = opts[ans]
    cl = correct.lower()
    domain = classify_mcq(q)
    pool = {
        ("a", "i"): ["Rs12.1 trillion", "Rs15.3 trillion", "Rs20.0 trillion"],
        ("b", "iv"): ["Newton's third law", "Ohm's law", "Boyle's law"],
        ("c", "v"): ["Vitamin K", "Vitamin E", "Vitamin B12"],
        ("h", "iii"): ["Pascal", "Kelvin", "Ampere"],
    }
    alts = pool.get(domain, ["Option B", "Option C", "Option D"])
    ai = 0
    for L in "ABCD":
        if L == ans:
            continue
        v = str(opts[L]).strip()
        if BAD_DISTRACTOR.match(v) or (len(cl) > 4 and v.lower() in ("himalayan brown bear", "high treason")):
            while ai < len(alts) and alts[ai].lower() == cl:
                ai += 1
            if ai < len(alts):
                opts[L] = alts[ai]
                ai += 1
    q["options"] = opts
    return q


def enrich_explanation(q):
    e = (q.get("explanation") or "").strip()
    note = KNOWN_PDF_CONFLICTS.get(q["id"])
    if note and note.split(".")[0] not in e:
        e = (e + " Note: " + note).strip()
    # shorten noisy multi-paragraph to 1-3 sentences where possible
    if "⚠" in e:
        e = re.sub(r"\s*⚠[^\n]*", "", e)
    lines = [x.strip() for x in re.split(r"\n+", e) if x.strip()]
    if len(lines) > 4:
        e = " ".join(lines[:3])
    if not e:
        e = f"The PDF key marks ({q['options'][q['answer']]})."
    q["explanation"] = e
    return q


def chunks(ids, size):
    out = []
    for i in range(0, len(ids), size):
        out.append(ids[i : i + size])
    return out


def main():
    doc = json.load(open(BANK_PATH, encoding="utf-8"))
    qs = doc["questions"]
    if len(qs) != 6346:
        sys.exit(f"expected 6346 questions, got {len(qs)}")

    by_sec_sub = {}
    id_to_q = {}
    counts = {}

    for q in qs:
        sec, sub = classify_mcq(q)
        sec, sub = spot_fix_overrides(q, sec, sub)
        q["syllabusSection"] = sec
        q["syllabusSubPoint"] = sub
        improve_distractors(q)
        enrich_explanation(q)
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
            sec_entry["subPoints"].append(
                {
                    "id": sp_id,
                    "label": sp_label,
                    "count": len(ids),
                    "packs": packs,
                }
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

        # section question file
        sec_qs = [id_to_q[i] for i in sec_all_ids]
        sec_doc = {
            "section": sec_id,
            "title": sec_meta["title"],
            "count": len(sec_qs),
            "questions": sec_qs,
        }
        with open(os.path.join(OUT_DIR, f"section-{sec_id}.json"), "w", encoding="utf-8") as f:
            json.dump(sec_doc, f, ensure_ascii=False, indent=1)

    with open(os.path.join(OUT_DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)

    with open(BANK_PATH, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)

    # js bundle (metadata only)
    js_path = os.path.join(HERE, "js/pms-gk-syllabus-data.js")
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("// AUTO-GENERATED by scripts/build-pms-gk-syllabus.py\n")
        f.write("window.PMS_GK_SYLLABUS = ")
        json.dump(index, f, ensure_ascii=False, indent=1)
        f.write(";\n")

    total_assigned = sum(counts.values())
    print(f"Classified {total_assigned} MCQs")
    if total_assigned != 6346:
        sys.exit("classification count mismatch")

    print("\nCounts per section.sub:")
    for k in sorted(counts.keys()):
        print(f"  {k}: {counts[k]}")
    for sec in index["sections"]:
        print(f"\nSection {sec['id']} ({sec['title']}): {sec['count']}")


if __name__ == "__main__":
    main()