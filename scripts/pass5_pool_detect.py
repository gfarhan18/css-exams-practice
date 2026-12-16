"""Shared pool-distractor detector for pass5 verification."""
from __future__ import annotations

import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
PASS4_COMBINED = os.path.join(
    HERE, "data/practice/pms-gk-syllabus/pass4/pass4-combined.json"
)


def load_questions():
    return json.load(open(BANK, encoding="utf-8"))["questions"]


def load_subpoint_map(qs):
    if os.path.isfile(PASS4_COMBINED):
        p4 = json.load(open(PASS4_COMBINED, encoding="utf-8"))
        if len(p4.get("map", {})) == len(qs):
            return {q["id"]: p4["map"][str(q["id"])] for q in qs}
    return {
        q["id"]: f"{q.get('syllabusSection')}.{q.get('syllabusSubPoint')}" for q in qs
    }


def build_correct_index(qs, subpoint_map):
    """Map lowercased correct text -> list of (id, subpoint)."""
    idx = defaultdict(list)
    for q in qs:
        ans = q["options"][q["answer"]].strip().lower()
        idx[ans].append((q["id"], subpoint_map[q["id"]]))
    return idx


def pool_hits_for_question(q, subpoint_map, correct_index):
    """Wrong options that equal another item's correct answer (different sub-point)."""
    qid = q["id"]
    mysp = subpoint_map[qid]
    hits = []
    for letter in "ABCD":
        if letter == q["answer"]:
            continue
        w = q["options"][letter].strip().lower()
        for oid, osp in correct_index.get(w, []):
            if oid != qid and osp != mysp:
                hits.append({"letter": letter, "text": q["options"][letter], "fromId": oid, "fromSp": osp})
                break
    return hits


def pool_flagged_ids(qs=None, subpoint_map=None):
    if qs is None:
        qs = load_questions()
    if subpoint_map is None:
        subpoint_map = load_subpoint_map(qs)
    correct_index = build_correct_index(qs, subpoint_map)
    flagged = {}
    for q in qs:
        hits = pool_hits_for_question(q, subpoint_map, correct_index)
        if len(hits) >= 2:
            flagged[q["id"]] = hits
    return flagged


def definition_overlap_wrong(q, min_words=4, jaccard=0.45):
    """Wrong option heavily overlaps correct wording (semantic double-correct risk)."""
    correct = q["options"][q["answer"]].strip().lower()
    c_words = set(w for w in correct.split() if len(w) > 2)
    if len(c_words) < min_words:
        return []
    bad = []
    for letter in "ABCD":
        if letter == q["answer"]:
            continue
        wtext = q["options"][letter].strip().lower()
        w_words = set(x for x in wtext.split() if len(x) > 2)
        if len(w_words) < min_words:
            continue
        inter = len(c_words & w_words)
        union = len(c_words | w_words)
        if union and inter / union >= jaccard:
            bad.append(letter)
    return bad


def double_correct_flags(qs=None):
    if qs is None:
        qs = load_questions()
    flags = []
    for q in qs:
        correct = q["options"][q["answer"]].strip().lower()
        for letter in "ABCD":
            if letter == q["answer"]:
                continue
            if q["options"][letter].strip().lower() == correct:
                flags.append((q["id"], "duplicate_text", letter))
        for letter in definition_overlap_wrong(q):
            flags.append((q["id"], "definition_overlap", letter))
    return flags