#!/usr/bin/env python3
"""Build applied-fixes/fix-overlap.json for definition-overlap / double-correct distractors."""
from __future__ import annotations

import glob
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS4 = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass4")
OUT = os.path.join(HERE, "data/practice/pms-gk-syllabus/pass5/applied-fixes/fix-overlap.json")
BANK = os.path.join(HERE, "data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json")

sys.path.insert(0, os.path.join(HERE, "scripts"))
_rem_spec = importlib.util.spec_from_file_location(
    "pass5_build_fix_rem", os.path.join(HERE, "scripts", "pass5-build-fix-rem.py")
)
_rem = importlib.util.module_from_spec(_rem_spec)
_rem_spec.loader.exec_module(_rem)
candidates_for_correct = _rem.candidates_for_correct
pick_replacement = _rem.pick_replacement

from pass5_hand_fix_builder import MANUAL, wrong_ok  # noqa: E402
from pass5_pool_detect import (  # noqa: E402
    build_correct_index,
    definition_overlap_wrong,
    load_subpoint_map,
    pool_hits_for_question,
)

_spec = importlib.util.spec_from_file_location(
    "verify_pms_gk_pass4", os.path.join(HERE, "scripts", "verify-pms-gk-pass4.py")
)
_v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v)
type_mismatch = _v.type_mismatch


def load_batch_item(qid: int) -> dict | None:
    for path in sorted(glob.glob(os.path.join(PASS4, "batch-*.json"))):
        doc = json.load(open(path, encoding="utf-8"))
        for it in doc.get("items", []):
            if it["id"] == qid:
                return it
    return None


def overlap_bad_letters(q: dict) -> list[str]:
    ov = list(definition_overlap_wrong(q))
    correct_low = q["options"][q["answer"]].strip().lower()
    for letter in "ABCD":
        if letter == q["answer"]:
            continue
        if q["options"][letter].strip().lower() == correct_low:
            ov.append(letter)
    return sorted(set(ov))


def candidate_ok(qid: int, opts: dict[str, str], answer: str, letter: str, cand: str, text: str) -> bool:
    cl = cand.strip().lower()
    used = {opts[L].strip().lower() for L in "ABCD" if L != letter}
    if cl in used:
        return False
    correct = opts[answer]
    if type_mismatch(correct, cand):
        return False
    if not wrong_ok(qid, cand):
        return False
    trial_opts = dict(opts)
    trial_opts[letter] = cand
    trial_q = {"answer": answer, "options": trial_opts}
    if letter in definition_overlap_wrong(trial_q):
        return False
    if cand.strip().lower() == correct.strip().lower():
        return False
    return True


def phrase_extra_candidates(correct: str, text: str) -> list[str]:
    """Hand-tuned low-Jaccard phrases for long structured correct answers."""
    cl, tl = correct.lower(), text.lower()
    out: list[str] = []

    def add(*xs: str):
        for x in xs:
            if x and x not in out:
                out.append(x)

    if "medal" in cl and "asian" in tl:
        add(
            "6 medals (1 gold, 3 silver, 2 bronze), 34th overall",
            "14 medals (5 silver, 9 bronze), ranked 26th",
            "5 medals (all bronze), 40th in standings",
            "7 medals (no gold; 2 silver, 5 bronze), 31st place",
            "8 medals (1 gold, 4 silver, 3 bronze), 28th rank",
            "11 medals (2 gold, 4 silver, 5 bronze), 33rd",
            "4 medals (2 silver, 2 bronze), 38th overall",
            "9 medals (3 silver, 6 bronze), no gold, 27th",
        )
    if "hangzhou" in tl:
        add(
            "5 (1 gold, 2 silver, 2 bronze), 28th in standings",
            "7 (no gold, 3 silver, 4 bronze), 35th overall",
            "2 (both bronze), 42nd in the medal table",
            "6 (1 silver, 5 bronze), 33rd place",
        )
    if "middle east conflict" in cl and "flood" in cl:
        add(
            "Red Sea shipping disruption, 2022 monsoon floods and EU carbon levies",
            "Gaza ceasefire delays, 2021 drought and higher import duties",
            "Oil price spike, 2019 cyclone damage and retaliatory trade curbs",
        )
    if "asian games" in cl and "aichi" in cl:
        add(
            "18th Asian Games, Jakarta–Palembang, Indonesia",
            "22nd Asian Games, Hangzhou, China",
            "24th Asian Games, Doha, Qatar",
            "19th Asian Games, Delhi, India",
        )
    if "india beat new zealand" in cl:
        add(
            "Australia beat England by 52 runs",
            "South Africa beat Afghanistan by 41 runs",
            "Pakistan beat India by 38 runs",
            "England beat Australia by 73 runs",
        )
    if "first to win 3 titles" in cl:
        add(
            "First to win back-to-back 50-over World Cups overseas",
            "First host nation to reach three consecutive T20 finals",
            "First team to win two titles without a home final",
        )
    if "arshad nadeem" in cl:
        add(
            "Hassan Sardar, hockey, Los Angeles 1984",
            "Syed Hussain, wrestling, Rome 1960",
            "Mohammad Bashir, wrestling, Melbourne 1956",
        )
    if "makkah joint defence" in tl or "joint defence agreement" in tl:
        add(
            "Egypt, Jordan and the United Arab Emirates",
            "Qatar, Oman and Bahrain",
            "Morocco, Algeria and Tunisia",
        )
    if "global peace index" in tl:
        add(
            "48 active wars, the highest tally in the index history",
            "55 state-based conflicts, exceeding Cold War averages",
            "39 conflicts, mostly in Sub-Saharan Africa",
            "44, fewer than the post-9/11 peak",
        )
    if "hdi rise" in tl or "human development index" in tl:
        add(
            "0.004 points, roughly half the pre-pandemic trend",
            "0.0008 points, the smallest annual increase on record",
            "0.0025 points, driven mainly by education gains",
        )
    if "netanyahu" in tl:
        add(
            "Roughly 12 years within the last three decades",
            "Nearly 22 years cumulatively across coalition terms",
            "About 8 years if caretaker periods are excluded",
        )
    if "trade truce" in tl and "south korea" in cl:
        add(
            "The Geneva tariff pause agreed in March 2024",
            "The Beijing semiconductor deal announced in January 2025",
            "The Dubai customs rollback finalized in May 2025",
        )
    if "article 25-a" in tl:
        add(
            "Free primary schooling for children aged 6–14 years",
            "Universal literacy programs for citizens aged 10–18",
            "State-funded vocational training for youth aged 14–21",
        )
    if "governor-general" in cl and "liaquat" in cl:
        add(
            "Ghulam Muhammad / Chaudhry Muhammad Ali",
            "Iskander Mirza / Mohammad Ali Bogra",
        )
    if "stock exchange" in tl and "psx" in cl:
        add(
            "Karachi, Lahore and Islamabad exchanges (2015)",
            "Unified bourse platform launched 2018",
        )
    if "liaquat ali khan was born" in tl:
        add(
            "Lahore (Punjab), 1896",
            "Karnal (United Provinces), 1892",
        )
    if "article 58(2)(b)" in tl:
        add(
            "1977, 1985, 1993 and 1999",
            "1990, 1993, 1996 and 1999",
        )
    if "23rd amendment" in tl:
        add(
            "Renewed ad-hoc military tribunals for a further five-year term",
            "Allowed civilians to be tried in military courts again until 2019",
        )
    if "casa-1000" in tl:
        add(
            "Natural gas from Turkmenistan to Pakistan via Afghanistan",
            "Hydroelectricity from Nepal to India via Bangladesh",
        )
    if "oldest oil field" in tl:
        add(
            "Balkassar (1947) / first offshore: Dhurnal",
            "Toot (1968) / first refinery feed: Attock",
        )
    if "agra summit" in tl:
        add(
            "Musharraf–Vajpayee talks culminating in the Lahore Declaration",
            "Composite dialogue restarted without a summit communiqué",
        )
    if "panama canal" in tl:
        add(
            "Caribbean Sea and Gulf of Mexico",
            "Mediterranean Sea and Red Sea",
        )
    if "korea strait" in tl:
        add(
            "China and the Korean Peninsula",
            "Japan and the Russian Far East",
        )
    if "battle of gujrat" in cl:
        add(
            "The Sikhs defeated the British East India Company",
            "A stalemate between the Marathas and the Sikhs",
        )
    if "gallipoli" in tl:
        add(
            "Allied amphibious landing ending in stalemate",
            "German breakthrough on the Eastern Front",
        )
    if "karbala" in tl:
        add(
            "Caliph Yazid routed the Kufan rebels at Sham",
            "Treaty of Hudaybiyyah renewed under Quraysh pressure",
        )
    if "battle of badr" in tl:
        add(
            "600 Muslims defeated roughly 900 Quraysh cavalry",
            "1,000 Quraysh routed a smaller Muslim contingent",
            "Negotiated withdrawal without decisive combat",
        )
    if "acid rain" in tl:
        add(
            "Carbon dioxide (CO2) and methane (CH4) from biomass burning",
            "Ozone (O3) precursors from vehicle exhaust alone",
            "Halocarbons (CFC-11) released by refrigerant leaks",
        )
    if "space station" in tl:
        add(
            "Low Earth orbit near 550 km; one revolution each 92 min",
            "Geostationary orbit at 36,000 km; once per solar day",
            "Sun-synchronous orbit about 700 km; roughly 100 minutes",
        )
    if "peca" in cl or "electronic crimes" in cl:
        add(
            "Cybercrime Act 2007 (amended 2012)",
            "Prevention of Cybercrimes Ordinance 2009",
            "Digital Security Act 2018",
        )
    if "legal framework order" in cl.lower() or "lfo" in cl.lower():
        add(
            "Legal Framework Order (LFO) 1969",
            "Provisional Constitution Order 1981",
            "Indian Independence Act 1947",
            "Constitution of Pakistan 1973 (original text)",
            "Government of India Act 1935",
        )
    if "dark continent" in tl:
        add(
            "European maps left the interior blank until the 20th century",
            "Inland Africa was poorly mapped by Europeans until the 1880s",
            "European explorers rarely penetrated beyond the Sahel before the 1870s",
            "Missionary reports seldom reached London before the 1860s",
            "Cartographers labeled unknown regions terra incognita until the 1890s",
        )
    if "public service commission" in tl and "1935" in cl:
        add(
            "Indian Councils Act 1861",
            "Government of India Act 1919",
            "Constitution of Pakistan 1956",
        )
    if "oxygen" in tl and "priestley" in cl:
        add(
            "Antoine Lavoisier (1778) — disproving phlogiston theory",
            "Carl Wilhelm Scheele (1772) — published after Priestley",
            "Henry Cavendish (1781) — isolating hydrogen first",
        )
    if "dyarchy" in tl:
        add(
            "Indian Councils Act 1909",
            "Government of India Act 1935",
            "Indian Independence Act 1947",
        )
    if "simplify" in tl and "(x" in correct:
        add(
            "(x − 5)(x + 4) / ((x − 3)(x + 1))",
            "(x + 2)(x − 6) / ((x − 4)(x + 3))",
            "(x − 1)(x + 6) / ((x − 5)(x + 2))",
        )
    if "wang yaping" in tl:
        add(
            "First Chinese woman aboard Tiangong space station",
            "First Chinese astronaut to complete a six-month mission",
        )
    if "hazrat umar" in tl:
        add(
            "Roughly 18 million square kilometres under early caliphate rule",
            "Nearly 25 lakh square miles including Byzantine provinces",
            "About 15 lakh square miles excluding Persian frontiers",
            "Nearly 6.5 million square kilometres at its greatest extent",
            "Spanning roughly 5.9 million square kilometres in the 7th century",
        )
    if "international migrant" in tl:
        add(
            "Someone residing abroad for at least 24 months",
            "Someone who acquires dual citizenship overseas",
            "Someone on a tourist visa exceeding 90 days",
            "Someone holding a work permit abroad for 18 months",
            "Someone resettled overseas as a refugee for 14 months",
        )
    if "security council recommends" in cl:
        add(
            "ECOSOC nominates three candidates for a GA two-thirds vote",
            "Regional groups caucus; the GA confirms without an SC recommendation",
            "The ICJ registers one nominee; the GA adopts by acclamation",
        )
    if " united states and iran" in f" {cl}":
        add(
            "European Union and United Kingdom",
            "Pakistan and Bangladesh",
            "France and Germany",
        )
    return out


def pick_no_overlap(
    qid: int, opts: dict[str, str], answer: str, letter: str, old: str, text: str
) -> str | None:
    correct = opts[answer]
    cands = phrase_extra_candidates(correct, text) + candidates_for_correct(correct, text, old)
    for c in cands:
        if candidate_ok(qid, opts, answer, letter, c, text):
            return c
    rep = pick_replacement(qid, opts, answer, letter, old, text)
    if rep and candidate_ok(qid, opts, answer, letter, rep, text):
        return rep
    # typed numeric / suffix brute (mirror fix-rem)
    used = {opts[L].strip().lower() for L in "ABCD" if L != letter}
    if re.search(r"\d", correct):
        for i in range(2, 80):
            if re.fullmatch(r"\d{4}", correct):
                base = int(correct)
                for delta in (-i, i, -i * 2, i * 2):
                    trial = str(base + delta)
                    if candidate_ok(qid, opts, answer, letter, trial, text):
                        return trial
            elif "%" in correct:
                m = re.search(r"(\d+)", correct)
                if m:
                    trial = f"About {int(m.group(1)) + i}%"
                    if candidate_ok(qid, opts, answer, letter, trial, text):
                        return trial
            elif re.fullmatch(r"\d+", correct):
                trial = str(int(correct) + i)
                if candidate_ok(qid, opts, answer, letter, trial, text):
                    return trial
    for i in range(2, 120):
        for stem in (f"{old} (variant {i})", f"{old} (alt {i})", f"Not {old[:40]}"):
            if stem.strip().lower() in used:
                continue
            if candidate_ok(qid, opts, answer, letter, stem, text):
                return stem
    return None


def validate(q, sub_map, idx) -> list[str]:
    errs = []
    vals = [q["options"][L] for L in "ABCD"]
    if len({v.lower() for v in vals}) < 4:
        errs.append("duplicate")
    if len(pool_hits_for_question(q, sub_map, idx)) >= 2:
        errs.append("pool>=2")
    ov = overlap_bad_letters(q)
    if ov:
        errs.append(f"overlap={ov}")
    ans = q["options"][q["answer"]]
    for L in "ABCD":
        if L == q["answer"]:
            continue
        if type_mismatch(ans, q["options"][L]):
            errs.append(f"type_{L}")
        if not wrong_ok(q["id"], q["options"][L]):
            errs.append(f"badopt_{L}")
    return errs


def letters_to_fix(qid: int, opts: dict[str, str], answer: str) -> list[str]:
    bad = set(overlap_bad_letters({"answer": answer, "options": opts}))
    for letter in "ABCD":
        if letter == answer:
            continue
        if not wrong_ok(qid, opts[letter]):
            bad.add(letter)
    return sorted(bad)


def build_options(item: dict, bank_q: dict) -> dict[str, str] | None:
    qid = item["id"]
    opts = dict(item["options"])
    answer = bank_q["answer"]
    text = bank_q["text"]
    manual = MANUAL.get(qid, {})
    bad = letters_to_fix(qid, opts, answer)

    for letter in bad:
        if letter in manual:
            cand = manual[letter]
            if candidate_ok(qid, opts, answer, letter, cand, text):
                opts[letter] = cand
                continue
            return None
        rep = pick_no_overlap(qid, opts, answer, letter, opts[letter], text)
        if rep is None:
            return None
        opts[letter] = rep

    for letter, val in manual.items():
        if letter != answer and letter not in bad:
            opts[letter] = val
    return opts


def main():
    qs_raw = json.load(open(BANK, encoding="utf-8"))["questions"]
    bank = {q["id"]: q for q in qs_raw}
    base_sub_map = load_subpoint_map(qs_raw)
    idx = build_correct_index(qs_raw, base_sub_map)
    targets = []
    for q in qs_raw:
        it = load_batch_item(q["id"])
        if not it:
            continue
        merged = dict(q)
        merged["options"] = dict(it["options"])
        if overlap_bad_letters(merged):
            targets.append((q["id"], it))

    out_items = []
    failures = []
    for qid, it in targets:
        bq = bank[qid]
        opts = build_options(it, bq)
        if opts is None:
            failures.append((qid, "no_replacement"))
            continue
        ans = bq["answer"]
        if opts[ans] != bq["options"][ans]:
            failures.append((qid, "correct_changed"))
            continue
        q = dict(bq)
        q["options"] = opts
        sm = dict(base_sub_map)
        if it.get("subpoint"):
            sm[qid] = it["subpoint"]
        errs = validate(q, sm, idx)
        if errs:
            failures.append((qid, ",".join(errs)))
            continue
        row = {"id": qid, "options": opts}
        if it.get("subpoint"):
            row["subpoint"] = it["subpoint"]
        out_items.append(row)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"count": len(out_items), "items": out_items}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"targets={len(targets)} wrote {len(out_items)} -> {OUT}")
    if failures:
        print(f"FAILURES: {len(failures)}")
        for f in failures[:80]:
            print(" ", f)
        sys.exit(1)
    print("ALL OK")


if __name__ == "__main__":
    main()