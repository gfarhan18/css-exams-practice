#!/usr/bin/env python3
"""Merge hand-tuned TYPE_MANUAL entries into fix-type.json for stubborn export rows."""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORT = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/type-mismatch-export.json")
FIX_PATH = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/applied-fixes/fix-type.json")
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")

sys.path.insert(0, os.path.join(HERE, "scripts"))
from pass5_hand_fix_builder import wrong_ok  # noqa: E402
from pass5_pool_detect import build_correct_index, load_subpoint_map, pool_hits_for_question, definition_overlap_wrong  # noqa: E402

_rem_spec = importlib.util.spec_from_file_location("rem", os.path.join(HERE, "scripts", "pass5-build-fix-rem.py"))
_rem = importlib.util.module_from_spec(_rem_spec)
_rem_spec.loader.exec_module(_rem)
pick_replacement = _rem.pick_replacement
semantic_type_mismatch = _rem.semantic_type_mismatch

_spec = importlib.util.spec_from_file_location("v", os.path.join(HERE, "scripts", "verify-pms-gk-pass4.py"))
_v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v)
type_mismatch = _v.type_mismatch

TYPE_MANUAL: dict[int, dict[str, str]] = {
    35: {"B": "RSS-1", "D": "PakTES-1A"},
    446: {
        "A": "Rebuilding trust in multilateral institutions through decisive action",
        "D": "Rebuilding global trust through inclusive multilateral diplomacy",
    },
    523: {"A": "15", "B": "22", "C": "33"},
    545: {
        "A": "Nepali Congress, led by Sher Bahadur Deuba",
        "C": "Janata Samajbadi Party, led by Upendra Yadav",
    },
    766: {
        "A": "IFPRI, Concern Worldwide and Action Against Hunger",
        "D": "Action Against Hunger, IFPRI and Concern Worldwide",
    },
    862: {
        "C": "The Secretary-General proposes; the Security Council confirms",
        "D": "The Economic and Social Council selects; the Secretariat installs",
    },
    889: {"C": "15", "D": "33"},
    1009: {"A": "15", "C": "22", "D": "33"},
    5546: {"B": "About 5,500 K", "C": "About 6,200 K", "D": "About 5,900 K"},
    5777: {
        "A": "Ayub Khan (1958) only",
        "B": "Yahya Khan (1969) only",
        "C": "Yahya Khan (1969) and Field Marshal Asim Munir",
    },
    5790: {"A": "1965 war", "C": "1999 Kargil conflict"},
    5897: {"B": "2025–2027", "D": "2027–2029"},
    5911: {"A": "Orangi Pilot Project and low-cost housing schemes"},
    6074: {"B": "About 99,500 km²"},
    6280: {"A": "8 years", "B": "9 years", "C": "3 years"},
}


def build_all():
    export = json.load(open(EXPORT, encoding="utf-8"))
    qs_raw = json.load(open(BANK, encoding="utf-8"))["questions"]
    bank = {q["id"]: q for q in qs_raw}
    sub_map = load_subpoint_map(qs_raw)
    idx = build_correct_index(qs_raw, sub_map)
    out_items = []
    failures = []

    for item in export["items"]:
        qid = item["id"]
        opts = dict(item["options"])
        answer = item["answer"]
        bad = set(item["badLetters"])
        text = item["text"]
        manual = TYPE_MANUAL.get(qid, {})
        for letter, val in manual.items():
            if letter != answer:
                opts[letter] = val
        for letter in sorted(bad):
            correct = opts[answer]
            old = opts[letter]
            if letter in manual:
                opts[letter] = manual[letter]
                continue
            if not type_mismatch(correct, old) and not semantic_type_mismatch(correct, old, text):
                continue
            rep = pick_replacement(qid, opts, answer, letter, old, text)
            if rep is None:
                failures.append((qid, letter, "no_replacement"))
                break
            opts[letter] = rep
        else:
            ans = bank[qid]["answer"]
            if opts[ans] != bank[qid]["options"][ans]:
                failures.append((qid, "-", "correct_changed"))
                continue
            q = dict(bank[qid])
            q["options"] = opts
            sm = dict(sub_map)
            if item.get("subpoint"):
                sm[qid] = item["subpoint"]
            vals = [opts[L] for L in "ABCD"]
            errs = []
            if len({v.lower() for v in vals}) < 4:
                errs.append("duplicate")
            if len(pool_hits_for_question(q, sm, idx)) >= 2:
                errs.append("pool")
            for L in bad:
                if type_mismatch(opts[ans], opts[L]) or semantic_type_mismatch(opts[ans], opts[L], text):
                    errs.append(f"type_{L}")
            for L in "ABCD":
                if L != ans and not wrong_ok(qid, opts[L]):
                    errs.append(f"badopt_{L}")
            ov = definition_overlap_wrong(q)
            if ov:
                errs.append(f"overlap={ov}")
            if errs:
                failures.append((qid, "-", ",".join(errs)))
                continue
            row = {"id": qid, "options": opts}
            if item.get("subpoint"):
                row["subpoint"] = item["subpoint"]
            out_items.append(row)

    json.dump(
        {"count": len(out_items), "items": out_items},
        open(FIX_PATH, "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=2,
    )
    print(f"Wrote {len(out_items)}/{len(export['items'])}")
    if failures:
        print("FAILURES", len(failures))
        for f in failures:
            print(" ", f)
        sys.exit(1)
    print("ALL OK")


if __name__ == "__main__":
    build_all()