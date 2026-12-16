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
    97: {"C": "It is Alfred Nobel's birthday"},
    111: {
        "A": "Harry Kane (England), 8 goals",
        "B": "Lautaro Martínez (Argentina), 9 goals",
        "D": "Antoine Griezmann (France), 6 goals",
    },
    164: {"C": "Nepali Congress and allied parties"},
    350: {
        "B": "Stand-By Arrangement without a climate window",
        "C": "Extended Fund Facility with no sustainability tranche",
    },
    495: {"D": "Andrzej Duda"},
    569: {"D": "Signing of the Abraham Accords in Washington"},
    666: {"B": "Nangarhar province"},
    742: {"D": "Tehrik-i-Taliban Pakistan (TTP) and affiliates"},
    1114: {"D": "Phillips curve"},
    1180: {"B": "Sir Abdullah Haroon"},
    1241: {"A": "Powers and jurisdiction of the Federal Shariat Court"},
    1460: {
        "B": "Ghulam Muhammad",
    },
    1461: {
        "A": "Ghulam Muhammad",
    },
    1530: {"C": "Geneva, Switzerland"},
    1583: {
        "C": "Steve Jobs & Steve Wozniak / Larry Page & Sergey Brin",
    },
    2651: {
        "A": "Reflection, refraction and dispersion of sunlight in raindrops",
    },
    3122: {
        "C": "A laboratory instrument that measures acidity and outputs a digital reading",
    },
    3268: {"C": "Istor-o-Nal"},
    3459: {"B": "UK Online Safety Act"},
    3591: {
        "A": "Injil–Isa, Tawrat–Musa, Zabur–Dawud, Quran–Muhammad ﷺ",
    },
    3657: {
        "A": "Aam-ul-Hijra (migration to Madinah), about 622 AD",
    },
    3711: {"C": "Hazrat Sawdah bint Zam'a"},
    3723: {"A": "Halimah al-Sa'diyah (the wet nurse)"},
    3920: {"B": "K. K. Aziz"},
    3981: {"D": "Abu Rayhan al-Biruni"},
    4145: {"B": "Hydrogen sulfide and nitrogen"},
    4375: {"C": "Official residence of the British monarch"},
    4398: {"D": "Glucose and galactose"},
    4533: {"B": "Adam Smith, The Wealth of Nations"},
    4635: {"D": "South Africa"},
    4876: {"D": "Sound pressure level in decibels"},
    4931: {"B": "One's generous benefactor or patron"},
    4954: {"D": "Hyderabad (Deccan) princely state"},
    4972: {"A": "Bifocal spectacles"},
    5026: {"B": "Maulana Abul Kalam Azad and Hasrat Mohani"},
    5030: {"C": "Strait of Gibraltar"},
    5079: {
        "B": "Ranikot Fort and Kot Diji Fort",
        "C": "Taxila and Mohenjo-daro archaeological sites",
    },
    5095: {"B": "Qudratullah Shahab"},
    5133: {"A": "Nevada, USA", "B": "California, USA"},
    5136: {"A": "Femoral artery", "B": "Radial artery"},
    5149: {"D": "A complete surprise / out of nowhere"},
    5244: {"A": "Trivial / petty", "D": "Negligible / trifling"},
    5304: {"B": "Equal to the weight at the surface"},
    5407: {"A": "Cold war", "B": "Arms-control dialogue"},
    5411: {"B": "August", "C": "June", "D": "September"},
    5453: {"A": "DNA ligases"},
    5465: {"B": "A ∪ B = ∅"},
    5553: {"C": "Complete anarchy and misrule"},
    5585: {"C": "Ctrl + Enter"},
    5608: {"D": "Kenneth N. Waltz"},
    5793: {"A": "Wah Cantonment (Wah Cantt)"},
    5800: {"B": "Line chart"},
    5809: {"C": "An unwitting agent used by another"},
    5835: {"C": "Thomas Edison"},
    5878: {"A": "Steve Jobs and Steve Wozniak"},
    5886: {
        "C": "Logistics Exchange Memorandum of Agreement (LEMOA)",
    },
    5956: {
        "B": "Hari Singh, for Rs 5.5 million",
        "C": "Ranjit Singh, for Rs 10 million",
    },
    6002: {"B": "Masjid Quba in Madinah"},
    6006: {
        "B": "First Chinese woman to travel to space",
        "C": "First female commander of a Shenzhou mission",
    },
    6023: {"A": "Islamabad United"},
    6049: {"C": "Cardiac output per minute", "D": "Ejection fraction"},
    6089: {"C": "Joint maritime patrol cooperation"},
    6183: {"B": "Refraction and scattering in the fibre core"},
    6214: {"A": "Sir Chaudhry Khaliquzzaman and Nawab Bahadur Yar Jung"},
    6219: {"A": "Winston Churchill", "C": "Cordell Hull"},
    6221: {"C": "Begum Jahan Ara Shahnawaz"},
    6242: {"D": "Sajid Sadpara"},
    6297: {"B": "Firuz Shah Tughlaq"},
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