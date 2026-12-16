#!/usr/bin/env python3
"""Apply hand-curated pass4 batch fixes (options/subpoint only). Not auto-generated."""
import json
import sys

# id -> {subpoint?, A?, B?, C?, D?}
FIXES = {
    3168: {"subpoint": "b.v", "A": "Copper", "B": "Gold", "C": "Aluminium"},
    3564: {
        "subpoint": "f.v",
        "A": "On-demand computing services delivered over a network",
        "B": "Storing files only on a local hard drive",
        "D": "A type of desktop operating system kernel",
    },
    2539: {"subpoint": "c.i", "A": "Antonie van Leeuwenhoek", "B": "Matthias Schleiden", "D": "Rudolf Virchow"},
    4610: {"subpoint": "j.all", "B": "Comparison (simile)", "C": "Exaggeration (hyperbole)", "D": "Personification"},
    492: {
        "A": "The CDP won 218 seats, below a majority",
        "B": "The LDP–Komeito bloc won 264 seats combined",
        "D": "The Japan Innovation Party won 172 seats, largest single party",
    },
    569: {
        "D": "High-level GCC summit in Riyadh",
        "A": "UN General Assembly session in New York",
        "B": "G7 leaders' meeting in Hiroshima",
    },
    572: {
        "C": "Article 6.4 mechanism for carbon removals only",
        "A": "Article 6.1 for international transfers",
        "D": "Article 6.8 for non-market approaches",
    },
    587: {
        "C": "Government of Pakistan (100% state retention)",
        "A": "Emirates airline-led Gulf consortium",
        "B": "Turkish Airlines and Qatar Airways partnership",
    },
    589: {
        "subpoint": "a.i",
        "A": "Saudi Public Investment Fund, Etihad, and Qatar Airways",
        "B": "Blue World City, Bahria Town, and DHA corporate sponsors",
        "C": "PIA employees' union and pension fund only",
    },
    2280: {"A": "Snow leopard", "B": "Himalayan ibex", "C": "Urial"},
    2396: {"D": "X-rays only", "A": "Ultrasound waves", "C": "Ionising ultraviolet light"},
    3062: {"B": "Permanent dry desert wind only", "C": "Daily sea breeze with no rain", "D": "Year-round polar airflow"},
    3069: {"A": "Low-pressure cyclonic storm", "B": "Intertropical convergence zone", "D": "Cold front thunderstorm cluster"},
    2773: {"B": "Poikilotherms (ectotherms)", "A": "Homeotherms", "D": "Endotherms"},
    2796: {"A": "International trade in endangered species", "B": "Marine fisheries quotas", "D": "Ozone-depleting chemicals"},
    2429: {"C": "Clay, feldspar, and water only", "A": "Iron ore and coke", "B": "Portland cement and gravel"},
    4695: {"B": "Mikhail Gorbachev", "A": "Leonid Brezhnev", "D": "Nikita Khrushchev"},
    3291: {"B": "Karakoram range, Gilgit-Baltistan", "A": "Himalayas near Kashmir", "D": "Hindu Kush, Afghanistan"},
    3554: {"B": "Marvin Minsky", "A": "Alan Turing", "C": "John von Neumann"},
    4497: {"B": "Medellín", "C": "Cali", "D": "Cartagena"},
    4829: {"B": "In good faith", "C": "By itself / per se", "D": "Among other things"},
    1869: {"B": "Nelson Mandela", "A": "Desmond Tutu", "C": "Cyril Ramaphosa"},
    2193: {"A": "Geneva, Switzerland", "B": "Rome, Italy", "C": "Nairobi, Kenya"},
    2980: {"A": "Bronze", "B": "Brass", "D": "Steel"},
    2605: {
        "subpoint": "d.i",
        "A": "Build coal-fired power plants along riverbanks",
        "C": "Expand cotton exports by draining all wetlands",
        "D": "Construct new motorway corridors through flood plains only",
    },
    3912: {
        "subpoint": "a.xii",
        "A": "Mohsin Hamid",
        "C": "Bapsi Sidhwa",
        "D": "Mohammed Hanif",
    },
    4203: {"C": "Karachi", "A": "Islamabad", "B": "Rawalpindi"},
}


def main():
    by_batch = {}
    for qid in FIXES:
        batch = (qid - 1) // 150 + 1
        by_batch.setdefault(batch, []).append(qid)

    base = "data/practice/pms-gk-syllabus/pass4"
    bank = {q["id"]: q for q in json.load(open("data/practice/pms-gk-mcqs/pms-gk-mcqs-practice.json"))["questions"]}
    for batch, qids in sorted(by_batch.items()):
        path = f"{base}/batch-{batch:03d}.json"
        doc = json.load(open(path, encoding="utf-8"))
        idmap = {it["id"]: it for it in doc["items"]}
        for qid in qids:
            it = idmap[qid]
            fx = FIXES[qid]
            if "subpoint" in fx:
                it["subpoint"] = fx["subpoint"]
            for k, v in fx.items():
                if k in "ABCD":
                    it["options"][k] = v
            ans = bank[qid]["answer"]
            if it["options"][ans] != bank[qid]["options"][ans]:
                sys.exit(f"Q{qid}: would change correct answer")
        json.dump(doc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("patched", path, qids)

    print("OK")


if __name__ == "__main__":
    main()