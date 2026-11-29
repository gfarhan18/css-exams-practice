#!/usr/bin/env python3
"""Convert source past-paper JSON (sentence correction, punctuation, voices, prepositions) into data/practice/*.json."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "data", "sources", "english-grammar")
LETTERS = ["A", "B", "C", "D"]


def sources_list(item):
    s = item.get("sources")
    if isinstance(s, list) and s:
        return [str(x) for x in s]
    return []


def section_from_sources(sources):
    return " · ".join(sources) if sources else ""


def year_topic_ids(sources):
    out = []
    for src in sources:
        m = re.match(r"(CSS|PMS)\s+(\d{4})", src)
        if m:
            out.append(f"{m.group(1).lower()}-{m.group(2)}")
    return out


def write_json(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")


def bank_shell(bank_id, name, title, subtitle, answer_key, source_urls):
    return {
        "id": bank_id,
        "name": name,
        "title": title,
        "subtitle": subtitle,
        "bank": bank_id,
        "year": None,
        "rtl": False,
        "answerKeyNote": answer_key,
        "source": source_urls if isinstance(source_urls, list) else [source_urls],
        "questions": [],
    }


def mcq_question(n, item, sources, text, explanation_parts):
    opts = item["options"]
    if len(opts) != 4:
        sys.exit(f"item {item.get('id')}: need 4 options")
    if item.get("answerIndex") not in (0, 1, 2, 3):
        sys.exit(f"item {item.get('id')}: bad answerIndex")
    section = section_from_sources(sources)
    options = {L: opts[i] for i, L in enumerate(LETTERS)}
    exp_parts = list(explanation_parts)
    if item.get("explanation"):
        exp_parts.append(item["explanation"])
    if sources:
        exp_parts.append("Source: " + ", ".join(sources) + ".")
    q = {
        "id": n,
        "srcId": item["id"],
        "text": ((section + " — ") if section else "") + text,
        "options": options,
        "answer": LETTERS[item["answerIndex"]],
        "explanation": "\n".join(exp_parts),
        "section": section,
        "sources": sources,
        "caveat": item.get("caveat", ""),
    }
    if "alreadyCorrect" in item:
        q["alreadyCorrect"] = bool(item["alreadyCorrect"])
    if item.get("category"):
        q["category"] = item["category"]
    if item.get("direction"):
        q["direction"] = item["direction"]
    return q


def write_mcq_bank(raw, bank_id, folder, practice_name, name, topic_label_fn, text_fn, subtitle_fn, extra_exp=None, extra_q=None, topic_suffix=""):
    root = os.path.join(HERE, "data", "practice", folder)
    doc = bank_shell(
        bank_id,
        name,
        raw["title"],
        subtitle_fn(raw),
        raw["sourceNote"],
        [
            "https://cssaspirants.pk/css-past-papers/english-precis-and-composition/",
            "https://www.ppsc.gop.pk/PMSPastPapers.aspx",
        ],
    )
    by_topic = {}
    for n, item in enumerate(raw["items"], 1):
        sources = sources_list(item)
        lead = extra_exp(item) if extra_exp else []
        q = mcq_question(n, item, sources, text_fn(item), lead)
        if extra_q:
            extra_q(q, item)
        doc["questions"].append(q)
        for tid in year_topic_ids(sources):
            by_topic.setdefault(tid, []).append(q)
    write_json(os.path.join(root, practice_name), doc)
    for tid, qs in sorted(by_topic.items()):
        m = re.match(r"(css|pms)-(\d{4})", tid)
        nice = (m.group(1).upper() + " " + m.group(2)) if m else tid
        tdoc = {
            "id": f"{bank_id}-{tid}",
            "name": topic_label_fn(nice),
            "title": topic_label_fn(nice),
            "subtitle": f"{len(qs)} MCQs",
            "bank": bank_id,
            "questions": qs,
        }
        write_json(os.path.join(root, "by-topic", f"{tid}{topic_suffix}.json"), tdoc)
    return len(doc["questions"])


def import_prepositions():
    raw = json.load(open(os.path.join(SRC, "prepositions.json"), encoding="utf-8"))

    def text(item):
        return item["sentence"]

    def extra_exp(item):
        return (["Completed: " + item["completed"]] if item.get("completed") else [])

    def extra_q(q, item):
        q["completed"] = item.get("completed", "")
        q["originalFormat"] = item.get("originalFormat", "")

    return write_mcq_bank(
        raw,
        "english-prepositions",
        "english-prepositions",
        "english-prepositions-practice.json",
        "English Prepositions",
        lambda nice: f"English Prepositions: {nice}",
        text,
        lambda r: f"CSS Precis 2017–2026 + PMS English Precis 2019–2024 · {r['itemCount']} MCQs",
        extra_exp=extra_exp,
        extra_q=extra_q,
        topic_suffix="-prepositions",
    )


def import_sentence_correction():
    raw = json.load(open(os.path.join(SRC, "sentence-correction.json"), encoding="utf-8"))

    def text(item):
        return f'Choose the correct version of: "{item["incorrect"]}"'

    return write_mcq_bank(
        raw,
        "english-sentence-correction",
        "english-sentence-correction",
        "english-sentence-correction-practice.json",
        "Sentence Correction",
        lambda nice: f"Sentence Correction: {nice}",
        text,
        lambda r: f"CSS Precis 2016–2026 · {r['itemCount']} MCQs",
    )


def import_voices():
    raw = json.load(open(os.path.join(SRC, "voices.json"), encoding="utf-8"))

    def text(item):
        return f'{item["direction"]}: "{item["original"]}"'

    return write_mcq_bank(
        raw,
        "english-voices",
        "english-voices",
        "english-voices-practice.json",
        "Change of Voice",
        lambda nice: f"Change of Voice: {nice}",
        text,
        lambda r: f"PMS English Precis 2019–2024 · {r['itemCount']} MCQs",
    )


def convert_punctuation(n, item, sources):
    section = section_from_sources(sources)
    notes = item.get("notes") or ""
    exp = notes
    if sources:
        exp = (exp + "\n" if exp else "") + "Source: " + ", ".join(sources) + "."
    return {
        "id": n,
        "srcId": item["id"],
        "section": section,
        "sources": sources,
        "prompt": item.get("unpunctuated", ""),
        "answer": item.get("punctuated", ""),
        "explanation": exp,
        "notes": notes,
        "caveat": item.get("caveat", ""),
        "subkind": item.get("kind", "sentence"),
    }


def import_punctuation_study():
    path = os.path.join(SRC, "punctuation.json")
    raw = json.load(open(path, encoding="utf-8"))
    bank_id = "english-punctuation"
    root = os.path.join(HERE, "data", "practice", bank_id)
    doc = bank_shell(
        bank_id,
        "Punctuation",
        raw["title"],
        f"CSS Precis 2016–2026 · {raw['itemCount']} items (paragraphs & sentences)",
        raw["sourceNote"],
        [
            "https://cssaspirants.pk/css-past-papers/english-precis-and-composition/",
            "https://www.ppsc.gop.pk/PMSPastPapers.aspx",
        ],
    )
    by_topic = {}
    for n, item in enumerate(raw["items"], 1):
        sources = sources_list(item)
        q = convert_punctuation(n, item, sources)
        doc["questions"].append(q)
        for tid in year_topic_ids(sources):
            by_topic.setdefault(tid, []).append(q)
    write_json(os.path.join(root, "english-punctuation-practice.json"), doc)
    for tid, qs in sorted(by_topic.items()):
        m = re.match(r"(css|pms)-(\d{4})", tid)
        nice = (m.group(1).upper() + " " + m.group(2)) if m else tid
        tdoc = {
            "id": f"{bank_id}-{tid}",
            "name": f"Punctuation: {nice}",
            "title": f"Punctuation: {nice}",
            "subtitle": f"{len(qs)} items",
            "bank": bank_id,
            "questions": qs,
        }
        write_json(os.path.join(root, "by-topic", f"{tid}.json"), tdoc)
    return len(doc["questions"])


def main():
    needed = ("sentence-correction.json", "punctuation.json", "voices.json", "prepositions.json")
    for name in needed:
        if not os.path.exists(os.path.join(SRC, name)):
            sys.exit(f"Missing {SRC}/{name}")
    counts = {
        "prepositions": import_prepositions(),
        "sentence-correction": import_sentence_correction(),
        "punctuation": import_punctuation_study(),
        "voices": import_voices(),
    }
    print("Imported:", counts)


if __name__ == "__main__":
    main()