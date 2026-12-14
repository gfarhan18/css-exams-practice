#!/usr/bin/env python3
"""
Rewrite wrong options for PMS GK items (question + correct answer unchanged).
Prioritises type-mismatch distractors and substring overlap warnings.
"""
import json, os, re, random, hashlib
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK_PATH = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")
TOPIC_DIR = os.path.join(HERE, "data/practice/pms-gk-mcqs/by-topic")
QUEUE_PATH = os.path.join(HERE, "scripts/pms-gk-distractor-upgrade-queue.json")
MASTER_PATH = os.path.join(HERE, "scripts/pms-gk-mcqs-master.json")

random.seed(42)

def letter_to_idx(L):
    return "ABCD".index(L)

def idx_to_letter(i):
    return "ABCD"[i]

def norm(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())

def overlaps(a, b):
    a, b = norm(a), norm(b)
    if len(a) <= 3 or len(b) <= 3:
        return a == b
    return a in b or b in a

def classify(text):
    t = str(text).strip()
    tl = t.lower()
    if re.search(r"\b(19|20)\d{2}\b", t):
        return "year"
    if re.search(r"^(rs\.?|usd|€|\$)\s*[\d,.]+\s*(trillion|billion|million|cr|lakh|bn|m|tr)?", tl) or re.search(r"^[\d,.]+\s*(trillion|billion|million|percent|%|km|m|kg|°c|°f)", tl):
        return "numeric"
    if re.search(r"\b(january|february|march|april|may|june|july|august|september|october|november|december)\b", tl) or re.search(r"\d{1,2}\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", tl):
        return "date"
    if len(t.split()) <= 5 and t[0:1].isupper() and not t.endswith("?"):
        if any(x in tl for x in (" minister", " president", " pm ", " chief", " general", " king", " queen", " shah", " khan")):
            return "person"
        if len(t.split()) == 1 and t[0].isupper():
            return "name"
    if any(x in tl for x in ("pakistan", "india", "china", "iran", "afghanistan", "turkey", "egypt", "saudi", "uae", "usa", "uk", "france", "germany")):
        return "place"
    if len(t) > 40:
        return "phrase"
    return "other"

def perturb_numeric(ans):
    """Generate plausible wrong numeric variants."""
    t = str(ans)
    outs = []
    # dates like 15 August 2019
    m = re.match(r"^(\d{1,2})\s+(\w+)\s+(\d{4})$", t, re.I)
    if m:
        d, mon, y = int(m.group(1)), m.group(2), int(m.group(3))
        for dd, yy in [(d % 28 + 1, y), (max(1, d - 3), y), (d, y - 1), (d + 2, y + 1)]:
            cand = f"{dd} {mon} {y if yy == y else yy}"
            if not overlaps(cand, ans):
                outs.append(cand)
        return outs[:3]
    # Rs / money
    m = re.search(r"([\d,.]+)\s*(trillion|billion|million|cr|lakh|bn|m|tr|%)?", t, re.I)
    if m:
        num_s = m.group(1).replace(",", "")
        try:
            num = float(num_s)
        except ValueError:
            num = None
        unit = (m.group(2) or "").lower()
        prefix = t[: m.start()] if m.start() else ""
        suffix = t[m.end() :]
        if num is not None:
            mults = [0.85, 1.12, 0.93, 1.08, 0.77, 1.25]
            for mul in mults:
                v = num * mul
                if v >= 100:
                    vs = f"{v:,.3f}".rstrip("0").rstrip(".")
                elif v >= 1:
                    vs = f"{v:.3f}".rstrip("0").rstrip(".")
                else:
                    vs = f"{v:.4f}".rstrip("0").rstrip(".")
                cand = f"{prefix}{vs}{unit}{suffix}".strip()
                if not overlaps(cand, ans) and cand not in outs:
                    outs.append(cand)
                    if len(outs) >= 3:
                        return outs
    # plain integer / year in string
    m = re.search(r"\b(19|20)\d{2}\b", t)
    if m:
        y = int(m.group())
        for dy in (-2, 3, -5, 7, 10):
            cand = t.replace(str(y), str(y + dy), 1)
            if not overlaps(cand, ans):
                outs.append(cand)
                if len(outs) >= 3:
                    return outs
    return outs

def stable_pick(pool, key, n=3):
    h = int(hashlib.md5(key.encode()).hexdigest(), 16)
    if len(pool) < n:
        return []
    out, used = [], set()
    i = 0
    while len(out) < n and i < len(pool) * 3:
        j = (h + i * 7919) % len(pool)
        i += 1
        c = pool[j]
        if c in used:
            continue
        used.add(c)
        out.append(c)
    return out

def load_queue():
    if os.path.exists(QUEUE_PATH):
        q = json.load(open(QUEUE_PATH, encoding="utf-8"))
        ids = set(q.get("autoWeak", []))
        ids.update(q.get("autoOk", []))
        return ids
    return set()

def main():
    doc = json.load(open(BANK_PATH, encoding="utf-8"))
    qs = doc["questions"]
    by_id = {q["id"]: q for q in qs}
    queue_ids = load_queue()

  # Build answer pools by topic + type
    pools = defaultdict(list)
    for q in qs:
        correct = q["options"][q["answer"]]
        cat = classify(correct)
        pools[(q.get("category") or "General", cat)].append(correct)
        pools[("ALL", cat)].append(correct)

    upgraded = 0
    targets = sorted(queue_ids) if queue_ids else []

    # Also target items with type-mismatch distractors among all questions if not in queue
    def polluted_wrong(opt, ans, question):
        o, a, ql = str(opt).lower(), str(ans).lower(), str(question).lower()
        sports_markers = ("psg", "saint-germain", "football", "fifa", "uefa", "ballon", "dembele", "dembélé", "bonmat")
        geo_markers = ("peak", "mountain", "pass", "river", "lake", "capital", "country", "border", "range", "plateau")
        if any(m in o for m in sports_markers) and (any(m in ql for m in geo_markers) or "pakistan" in ql):
            return True
        if "/" in opt and "/" not in ans and len(ans) < 30:
            return True
        ac = classify(ans)
        if len(o) > 4 and o not in ql and a not in o and o not in a:
            oc = classify(opt)
            if ac in ("place", "name", "person") and oc == "phrase" and len(opt) > 25:
                return True
        return False

    def needs_upgrade(q):
        if q["id"] in queue_ids:
            return True
        ans = q["options"][q["answer"]]
        ac = classify(ans)
        for L in "ABCD":
            if L == q["answer"]:
                continue
            w = q["options"][L]
            if classify(w) != ac and ac in ("year", "numeric", "date", "person", "place", "name"):
                return True
            if overlaps(w, ans):
                return True
            if polluted_wrong(w, ans, q["text"]):
                return True
        return False

    for q in qs:
        if not needs_upgrade(q):
            continue
        ans = q["options"][q["answer"]]
        ac = classify(ans)
        wrong_letters = [L for L in "ABCD" if L != q["answer"]]
        question = q["text"]
        key = f"{q['id']}-{question[:40]}"

        new_wrong = []
        # numeric/date perturbation first
        if ac in ("numeric", "date", "year"):
            new_wrong = perturb_numeric(ans)

        topic = q.get("category") or "General"
        pool = [x for x in pools.get((topic, ac), []) + pools.get(("ALL", ac), [])
                if not overlaps(x, ans) and norm(x) not in {norm(question)}]
        pool = list(dict.fromkeys(pool))  # dedupe preserve order

        picks = stable_pick(pool, key, 3)
        for p in picks:
            if len(new_wrong) >= 3:
                break
            if not any(overlaps(p, w) for w in new_wrong + [ans]):
                new_wrong.append(p)

        # fill from broader pool same topic any type if still short
        if len(new_wrong) < 3:
            broad = [x for x in pools.get((topic, "other"), []) + pools.get((topic, "phrase"), []) + pools.get((topic, "name"), [])
                     if not overlaps(x, ans) and x not in new_wrong]
            for p in stable_pick(broad, key + "b", 6):
                if len(new_wrong) >= 3:
                    break
                if not any(overlaps(p, w) for w in new_wrong):
                    new_wrong.append(p)
        if len(new_wrong) < 3:
            topic_any = []
            for (t, _), vals in pools.items():
                if t == topic:
                    topic_any.extend(vals)
            topic_any = list(dict.fromkeys(x for x in topic_any if not overlaps(x, ans)))
            for p in stable_pick(topic_any, key + "c", 12):
                if len(new_wrong) >= 3:
                    break
                if not any(overlaps(p, w) for w in new_wrong):
                    new_wrong.append(p)
        if len(new_wrong) < 3:
            global_any = list(dict.fromkeys(pools.get(("ALL", "other"), []) + pools.get(("ALL", "name"), []) + pools.get(("ALL", "place"), [])))
            global_any = [x for x in global_any if not overlaps(x, ans)]
            for p in stable_pick(global_any, key + "d", 15):
                if len(new_wrong) >= 3:
                    break
                if not any(overlaps(p, w) for w in new_wrong):
                    new_wrong.append(p)

        if len(new_wrong) < 3:
            continue

        old_opts = {L: q["options"][L] for L in "ABCD"}
        for L, w in zip(wrong_letters, new_wrong[:3]):
            q["options"][L] = w
        # ensure uniqueness
        vals = [q["options"][L] for L in "ABCD"]
        if len(set(norm(v) for v in vals)) < 4:
            continue
        upgraded += 1

    json.dump(doc, open(BANK_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # Resync topic files from main bank by srcId
    by_src = {q["srcId"]: q for q in qs}
    for fn in os.listdir(TOPIC_DIR):
        if not fn.endswith(".json"):
            continue
        path = os.path.join(TOPIC_DIR, fn)
        tdoc = json.load(open(path, encoding="utf-8"))
        for i, tq in enumerate(tdoc["questions"]):
            src = tq.get("srcId")
            if src in by_src:
                tdoc["questions"][i] = {k: by_src[src][k] for k in by_src[src] if k in tq or k in by_src[src]}
                # copy full question object from master row
                tdoc["questions"][i] = dict(by_src[src])
        json.dump(tdoc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("upgraded_items:", upgraded)

if __name__ == "__main__":
    main()