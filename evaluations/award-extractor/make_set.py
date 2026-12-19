"""Build the frozen award-extractor set per SPEC.md. Run: python -I make_set.py"""
import hashlib, json, random, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261219
MONEY = r"\$\s?\d[\d.,]*\s?(million|billion|bn|m)\b"
AWARD = r"\b(award(ed|s)?|contract|order|deal|buy|purchase|sale)\b"
money, award = re.compile(MONEY, re.I), re.compile(AWARD, re.I)

raw = (HERE / "pool.jsonl").read_bytes()
sha = hashlib.sha256(raw).hexdigest()
if not sha.startswith("5ae14ccc"):
    sys.exit(f"hash mismatch {sha}")
items = sorted((json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()), key=lambda x: x["id"])
assert len(items) == 584

def is_cand(it):
    t = (it["title"] or "") + " " + (it["content"] or "")
    return bool(money.search(t) and award.search(t))

def dedup(pool):
    seen, keep, dups = {}, [], []
    for it in pool:
        k = (it["title"], it["content"])
        if k in seen:
            dups.append({"id": it["id"], "duplicate_of": seen[k]})
        else:
            seen[k] = it["id"]; keep.append(it)
    return keep, dups

cands = [i for i in items if is_cand(i)]
non = [i for i in items if not is_cand(i)]
s1, d1 = dedup(cands)
non_d, d2 = dedup(non)
s2 = random.Random(SEED).sample(non_d, 30)
rows = [(i, "S1") for i in s1] + [(i, "S2") for i in s2]
random.Random(SEED).shuffle(rows)
cases, key = [], {}
for n, (it, st) in enumerate(rows, 1):
    cid = f"AW{n:03d}"
    cases.append({"case_id": cid, "source": it["source"], "title": it["title"], "content": it["content"],
                  "url": it["url"], "published_at": it["published_at"]})
    key[cid] = {"stratum": st, "item_id": it["id"]}
def w(name, obj):
    (HERE / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
w("cases.json", {"cases": cases})
w("key.json", key)
w("manifest.json", {
    "input": "defpress.jsonl", "pool_sha256": sha, "pool_items": len(items), "seed": SEED,
    "regex": {"money": MONEY, "award": AWARD, "flags": "IGNORECASE", "text": "title + ' ' + content"},
    "counts": {"candidates_raw": len(cands), "candidate_duplicates_removed": len(d1), "S1": len(s1),
               "non_candidates_raw": len(non), "non_candidate_duplicates_removed": len(d2),
               "S2": len(s2), "total_cases": len(cases)},
    "excluded_duplicates": {"S1_pool": d1, "S2_pool": d2},
})
print(len(cands), len(d1), len(non), len(d2), len(s1), len(s2), len(cases))
