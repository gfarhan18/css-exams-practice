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
    """Topic pack ids like css-2016 or pms-2019 from sources array."""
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


def bank_shell(bank_id, name, title, subtitle, answer_key, source_urls, source_note):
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


def import_prepositions():
    path = os.path.join(SRC, "prepositions.json")
    raw = json.load(open(path, encoding="utf-8"))
    bank_id = "english-prepositions"
    root = os.path.join(HERE, "data", "practice", bank_id)
    doc = bank_shell(
        bank_id,
        "English Prepositions",
        raw["title"],
        f"CSS Precis 2017–2026 + PMS English Precis 2019–2024 · {raw['itemCount']} MCQs",
        raw["sourceNote"],
        ["https://cssaspirants.pk/css-past-papers/english-precis-and-composition/", "https://www.ppsc.gop.pk/PMSPastPapers.aspx"],
        raw.get("sourceNote", ""),
    )
    by_topic = {}
    for n, item in enumerate(raw["items"], 1):
        sources = sources_list(item)
        section = section_from_sources(sources)
        opts = item["options"]
        if len(opts) != 4:
            sys.exit(f"prepositions item {item.get('id')}: need 4 options")
        options = {L: opts[i] for i, L in enumerate(LETTERS)}
        ans = LETTERS[item["answerIndex"]]
        exp_parts = []
        if item.get("completed"):
            exp_parts.append("Completed: " + item["completed"])
        if item.get("explanation"):
            exp_parts.append(item["explanation"])
        if sources:
            exp_parts.append("Source: " + ", ".join(sources) + ".")
        q = {
            "id": n,
            "srcId": item["id"],
            "text": (section + " — " if section else "") + item["sentence"],
            "options": options,
            "answer": ans,
            "explanation": "\n".join(exp_parts),
            "section": section,
            "sources": sources,
            "completed": item.get("completed", ""),
            "caveat": item.get("caveat", ""),
            "originalFormat": item.get("originalFormat", ""),
        }
        doc["questions"].append(q)
        for tid in year_topic_ids(sources):
            by_topic.setdefault(tid, []).append(q)
    write_json(os.path.join(root, "english-prepositions-practice.json"), doc)
    for tid, qs in sorted(by_topic.items()):
        label = tid.replace("-", " ").upper().replace("CSS", "CSS").replace("PMS", "PMS")
        m = re.match(r"(css|pms)-(\d{4})", tid)
        nice = (m.group(1).upper() + " " + m.group(2)) if m else label
        tdoc = {
            "id": f"{bank_id}-{tid}",
            "name": f"Prepositions: {nice}",
            "title": f"English Prepositions: {nice}",
            "subtitle": f"{len(qs)} MCQs",
            "bank": bank_id,
            "questions": qs,
        }
        write_json(os.path.join(root, "by-topic", f"{tid}-prepositions.json"), tdoc)
    return len(doc["questions"])


def import_study_bank(filename, bank_id, folder_name, name, icon_subtitle_fn):
    path = os.path.join(SRC, filename)
    raw = json.load(open(path, encoding="utf-8"))
    root = os.path.join(HERE, "data", "practice", folder_name)
    doc = bank_shell(
        bank_id,
        name,
        raw["title"],
        icon_subtitle_fn(raw),
        raw["sourceNote"],
        ["https://cssaspirants.pk/css-past-papers/english-precis-and-composition/", "https://www.ppsc.gop.pk/PMSPastPapers.aspx"],
        raw.get("sourceNote", ""),
    )
    by_topic = {}
    convert = CONVERTERS[bank_id]
    for n, item in enumerate(raw["items"], 1):
        sources = sources_list(item)
        q = convert(n, item, sources)
        doc["questions"].append(q)
        for tid in year_topic_ids(sources):
            by_topic.setdefault(tid, []).append(q)
    write_json(os.path.join(root, f"{folder_name}-practice.json"), doc)
    for tid, qs in sorted(by_topic.items()):
        m = re.match(r"(css|pms)-(\d{4})", tid)
        nice = (m.group(1).upper() + " " + m.group(2)) if m else tid
        tdoc = {
            "id": f"{bank_id}-{tid}",
            "name": f"{name}: {nice}",
            "title": f"{name}: {nice}",
            "subtitle": f"{len(qs)} items",
            "bank": bank_id,
            "questions": qs,
        }
        write_json(os.path.join(root, "by-topic", f"{tid}.json"), tdoc)
    return len(doc["questions"])


def convert_sentence_correction(n, item, sources):
    section = section_from_sources(sources)
    exp = item.get("explanation") or ""
    if sources:
        exp = (exp + "\n" if exp else "") + "Source: " + ", ".join(sources) + "."
    return {
        "id": n,
        "srcId": item["id"],
        "section": section,
        "sources": sources,
        "prompt": item.get("incorrect", ""),
        "answer": item.get("correct", ""),
        "explanation": exp,
        "caveat": item.get("caveat", ""),
        "alreadyCorrect": bool(item.get("alreadyCorrect")),
    }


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


def convert_voices(n, item, sources):
    section = section_from_sources(sources)
    exp = item.get("explanation") or ""
    if sources:
        exp = (exp + "\n" if exp else "") + "Source: " + ", ".join(sources) + "."
    return {
        "id": n,
        "srcId": item["id"],
        "section": section,
        "sources": sources,
        "prompt": item.get("original", ""),
        "answer": item.get("converted", ""),
        "explanation": exp,
        "caveat": item.get("caveat", ""),
        "direction": item.get("direction", ""),
    }


CONVERTERS = {
    "english-sentence-correction": convert_sentence_correction,
    "english-punctuation": convert_punctuation,
    "english-voices": convert_voices,
}


def main():
    for name in ("sentence-correction.json", "punctuation.json", "voices.json", "prepositions.json"):
        if not os.path.exists(os.path.join(SRC, name)):
            sys.exit(f"Missing {SRC}/{name}")
    os.makedirs(SRC, exist_ok=True)
    n_prep = import_prepositions()
    n_sc = import_study_bank(
        "sentence-correction.json",
        "english-sentence-correction",
        "english-sentence-correction",
        "Sentence Correction",
        lambda r: f"CSS Precis 2016–2026 · {r['itemCount']} sentences",
    )
    n_punct = import_study_bank(
        "punctuation.json",
        "english-punctuation",
        "english-punctuation",
        "Punctuation",
        lambda r: f"CSS Precis 2016–2026 · {r['itemCount']} items (paragraphs & sentences)",
    )
    n_voices = import_study_bank(
        "voices.json",
        "english-voices",
        "english-voices",
        "Change of Voice",
        lambda r: f"PMS English Precis 2019–2024 · {r['itemCount']} sentences",
    )
    print("Imported:", {"prepositions": n_prep, "sentence-correction": n_sc, "punctuation": n_punct, "voices": n_voices})


if __name__ == "__main__":
    main()