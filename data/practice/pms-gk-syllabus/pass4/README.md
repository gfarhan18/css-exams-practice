# Pass 4 — hand-authored syllabus + distractors

Each file `batch-NNN.json` covers **150** IDs in order (`batch-043` ends at 6346).

## Schema

```json
{
  "batch": 1,
  "idStart": 1,
  "idEnd": 150,
  "items": [
    {
      "id": 1,
      "subpoint": "a.i",
      "options": { "A": "…", "B": "…", "C": "…", "D": "…" },
      "explanation": "Correct answer: …"
    }
  ]
}
```

- **`subpoint`**: `section.sub` (sections a–k). No `a.xif` — use `a.xi`, `a.xii`, `a.ix`, `a.i`, etc.
- **`options`**: all four strings; **correct letter text must match the bank exactly** (merge script enforces).
- **`explanation`**: optional; if omitted, keep existing bank text. Otherwise must start with `Correct answer:`.
- Wrong options: same **type and domain** as the correct answer (no cross-domain pool picks).

## Commands

- Dump inputs: `python3 scripts/pass4-dump-range.py 1 150`
- Merge: `python3 scripts/pass4-merge-batches.py`
- Verify: `python3 scripts/verify-pms-gk-pass4.py`
- Build when complete: `python3 scripts/build-pms-gk-syllabus.py` (uses `pass4/pass4-combined.json` when 6346 entries exist)