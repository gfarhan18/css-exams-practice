#!/usr/bin/env python3
"""Hard gates for PMS GK pass-4 distractors and classification.

Scripts may read, merge, verify and build. This one only verifies.

Gates (all must pass before a merge):
  (a) Pool: 2+ wrong options equal the correct answer of another item
      in a different sub-point.
  (b) Filler: a non-numeric wrong-option string used in 6+ items
      across 3+ different sub-points.
  (c) Banned strings.
  (d) Digit / no-digit mismatch against the answer.
  (e) Exactly 4 unique options, answer text unchanged from git e2a25b9,
      and 6,346 unique ids.

The whitelist for (a) and (b) must stay under 100 entries, each with a reason.
"""
import glob
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

from pms_gk_syllabus_def import SYLLABUS  # noqa: E402

PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
LOCK = os.path.join(PASS4, "original-answers.json")
WHITELIST = os.path.join(HERE, "scripts/pms-gk-pass4-whitelist.json")
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
BASELINE_COMMIT = "e2a25b9"

LETTERS = "ABCD"
BANNED = re.compile(
    r"none of the above|all of the above|both of the above|none of these|all of these|"
    r"not publicly confirmed|under international review|\bplaceholder\b|^option [a-d]$",
    re.I,
)
CNIC = re.compile(r"\d{5}-\d{7}-\d")
FPSC = re.compile(r"cp\.fpsc\.gov\.pk", re.I)


def valid_codes():
    return {f"{sec}.{sp}" for sec, meta in SYLLABUS.items() for sp in meta["subs"]}


def norm(s):
    return re.sub(r"\s+", " ", str(s).strip()).casefold()


def has_digit(s):
    return bool(re.search(r"\d", str(s)))


def load_whitelist():
    doc = json.load(open(WHITELIST, encoding="utf-8"))
    pool = doc.get("pool") or []
    filler = doc.get("filler") or []
    entries = []
    pool_ids = set()
    filler_keys = set()
    for row in pool:
        reason = (row.get("reason") or "").strip()
        if not reason:
            entries.append("whitelist pool entry missing reason")
        pool_ids.add(int(row["id"]))
    for row in filler:
        reason = (row.get("reason") or "").strip()
        if not reason:
            entries.append("whitelist filler entry missing reason")
        filler_keys.add(norm(row.get("text") or ""))
    if len(pool) + len(filler) >= 100:
        entries.append(f"whitelist has {len(pool) + len(filler)} entries (must be under 100)")
    return pool_ids, filler_keys, len(pool) + len(filler), entries


def load_lock():
    doc = json.load(open(LOCK, encoding="utf-8"))
    if doc.get("commit") != BASELINE_COMMIT:
        print(f"WARNING: answer lock commit is {doc.get('commit')}, expected {BASELINE_COMMIT}")
    return doc["answers"]


def load_pass4_items(lock):
    paths = sorted(glob.glob(os.path.join(PASS4, "batch-*.json")))
    items = {}
    errors = []
    codes = valid_codes()
    for path in paths:
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items") or []:
            qid = int(it["id"])
            if qid in items:
                errors.append(f"duplicate id {qid}")
                continue
            base = lock.get(str(qid))
            if not base:
                errors.append(f"id {qid} missing from answer lock")
                continue
            opts = it.get("options") or {}
            if sorted(opts.keys()) != list(LETTERS):
                errors.append(f"id {qid}: options must be exactly A B C D")
                continue
            code = str(it.get("subPoint") or "").strip()
            if code not in codes:
                errors.append(f"id {qid}: bad subPoint {code!r}")
            items[qid] = {
                "id": qid,
                "sub": code,
                "answer": base["letter"],
                "options": {L: str(opts[L]).strip() for L in LETTERS},
            }
    return items, errors


def detect(items):
    """Return dict of gate results. `items` maps id -> record."""
    pool_ids_wl, filler_wl, wl_n, wl_errs = load_whitelist()
    pool_flags = []
    banned_flags = []
    type_flags = []
    unique_flags = []
    answer_flags = []

    ans_subs = defaultdict(set)
    for it in items.values():
        ans_subs[norm(it["options"][it["answer"]])].add(it["sub"])

    for it in items.values():
        opts = it["options"]
        letter = it["answer"]
        ans = opts[letter]
        vals = [opts[L] for L in LETTERS]
        if any(not v for v in vals) or len({norm(v) for v in vals}) != 4:
            unique_flags.append(it["id"])
        if FPSC.search(ans) or any(FPSC.search(v) for v in vals) or CNIC.search(ans):
            banned_flags.append(it["id"])
        wrongs = [opts[L] for L in LETTERS if L != letter]
        if any(BANNED.search(w.strip()) for w in wrongs):
            banned_flags.append(it["id"])
        ad = has_digit(ans)
        if any(has_digit(w) != ad for w in wrongs):
            type_flags.append(it["id"])
        hits = 0
        for w in wrongs:
            other = ans_subs.get(norm(w), set()) - {it["sub"]}
            if other:
                hits += 1
        if hits >= 2 and it["id"] not in pool_ids_wl:
            pool_flags.append(it["id"])

    # filler
    use = defaultdict(lambda: {"ids": set(), "subs": set(), "display": ""})
    for it in items.values():
        for L in LETTERS:
            if L == it["answer"]:
                continue
            raw = it["options"][L].strip()
            if has_digit(raw):
                continue
            key = norm(raw)
            use[key]["ids"].add(it["id"])
            use[key]["subs"].add(it["sub"])
            use[key]["display"] = raw
    filler_flags = []
    filler_items = set()
    for key, info in use.items():
        if key in filler_wl:
            continue
        if len(info["ids"]) >= 6 and len(info["subs"]) >= 3:
            filler_flags.append((info["display"], len(info["ids"]), len(info["subs"])))
            filler_items |= info["ids"]
    filler_flags.sort(key=lambda r: -r[1])

    counts = defaultdict(int)
    for it in items.values():
        counts[it["sub"]] += 1

    return {
        "pool": sorted(set(pool_flags)),
        "filler": filler_flags,
        "filler_items": filler_items,
        "banned": sorted(set(banned_flags)),
        "type": sorted(set(type_flags)),
        "unique": sorted(set(unique_flags)),
        "answer": answer_flags,
        "whitelist": wl_n,
        "whitelist_errors": wl_errs,
        "counts": dict(counts),
        "n": len(items),
    }


def check_answers(items, lock):
    bad = []
    for qid, it in items.items():
        base = lock.get(str(qid))
        if not base:
            bad.append(qid)
            continue
        if it["options"][base["letter"]] != str(base["text"]).strip():
            bad.append(qid)
    return bad


def print_report(rep, answer_bad, extra_errors):
    print("=== PMS GK pass4 hard gates ===")
    print(f"items: {rep['n']}")
    print(f"pool (a): {len(rep['pool'])}")
    print(f"filler strings (b): {len(rep['filler'])}  items touched: {len(rep['filler_items'])}")
    print(f"banned (c): {len(rep['banned'])}")
    print(f"type mismatch (d): {len(rep['type'])}")
    print(f"unique-option failures: {len(rep['unique'])}")
    print(f"answer changed (e): {len(answer_bad)}")
    print(f"whitelist entries: {rep['whitelist']}")
    if rep["filler"][:15]:
        print("\nTop filler strings:")
        for text, n, subs in rep["filler"][:15]:
            print(f"  {n:4d} across {subs} sub-points  {text[:80]}")
    if rep["pool"][:20]:
        print("\nPool sample ids:", ", ".join(str(i) for i in rep["pool"][:20]))
    if rep["type"][:20]:
        print("Type-mismatch sample ids:", ", ".join(str(i) for i in rep["type"][:20]))
    if answer_bad[:10]:
        print("Answer-changed sample ids:", ", ".join(str(i) for i in answer_bad[:10]))
    print("\n--- Counts per sub-point ---")
    for sec, meta in SYLLABUS.items():
        total = sum(rep["counts"].get(f"{sec}.{sp}", 0) for sp in meta["subs"])
        print(f"{sec}. {meta['title']}: {total}")
        for sp, label in meta["subs"].items():
            n = rep["counts"].get(f"{sec}.{sp}", 0)
            if n:
                print(f"   {sec}.{sp}: {n}")
    errs = list(extra_errors) + list(rep["whitelist_errors"])
    failed = False
    if rep["n"] != 6346 and "--partial" not in sys.argv:
        errs.append(f"count {rep['n']} != 6346")
    if rep["pool"]:
        errs.append(f"pool detector flagged {len(rep['pool'])} items")
    if rep["filler"]:
        errs.append(f"filler detector flagged {len(rep['filler'])} strings")
    if rep["banned"]:
        errs.append(f"banned strings in {len(rep['banned'])} items")
    if rep["type"]:
        errs.append(f"digit/no-digit mismatch in {len(rep['type'])} items")
    if rep["unique"]:
        errs.append(f"option uniqueness failed for {len(rep['unique'])} items")
    if answer_bad:
        errs.append(f"answer text changed for {len(answer_bad)} items")
    ids = set()
    # id coverage checked by caller via rep n and extra
    if errs:
        failed = True
        print("\nFAILED")
        for e in errs[:40]:
            print(" ", e)
    else:
        print("\nOK — all hard gates passed.")
    return failed


def main():
    lock = load_lock()
    if len(lock) != 6346:
        print(f"answer lock has {len(lock)} entries, expected 6346")
        sys.exit(1)
    items, errors = load_pass4_items(lock)
    missing = [i for i in range(1, 6347) if i not in items]
    if missing:
        errors.append(f"missing {len(missing)} ids, first {missing[:8]}")
    answer_bad = check_answers(items, lock)
    rep = detect(items)
    failed = print_report(rep, answer_bad, errors)
    # Built bank must carry the same options and sub-points (only with --bank).
    if "--bank" in sys.argv and os.path.isfile(BANK) and len(items) == 6346 and not errors:
        bank = {q["id"]: q for q in json.load(open(BANK, encoding="utf-8"))["questions"]}
        drift = []
        for qid, it in items.items():
            q = bank.get(qid)
            if not q:
                drift.append(qid)
                continue
            if f"{q.get('syllabusSection')}.{q.get('syllabusSubPoint')}" != it["sub"]:
                drift.append(qid)
                continue
            for L in LETTERS:
                if str(q["options"][L]).strip() != it["options"][L]:
                    drift.append(qid)
                    break
        if drift:
            print(f"\nBank drift vs pass4: {len(drift)} items (rebuild required). Sample {drift[:8]}")
            failed = True
        else:
            print("Bank matches pass4 options and sub-points.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
