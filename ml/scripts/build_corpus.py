"""Build a versioned corpus: validate -> deduplicate -> split -> data card.

  python scripts/build_corpus.py raw/*.jsonl --version v1 --out data/corpus_v1 \
      --holdout-generators qwen --holdout-humanizers stealthrl

Input: JSONL files whose lines follow aip_ml.corpus.Record. Output folder:
  train.jsonl dev.jsonl test.jsonl unseen.jsonl DATA_CARD.md manifest.json
"""
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from aip_ml.corpus import check_leakage, data_card, deduplicate, load_jsonl, save_jsonl, split, validate  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--by", default="source_topic", choices=["source_topic", "topic", "source"])
    ap.add_argument("--holdout-generators", nargs="*", default=[])
    ap.add_argument("--holdout-humanizers", nargs="*", default=[])
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    recs = [r for p in a.inputs for r in load_jsonl(p)]
    errors = [e for r in recs for e in validate(r)]
    if errors:
        print(f"{len(errors)} validation errors, first 20:", *errors[:20], sep="\n  ")
        sys.exit(1)
    kept, dropped = deduplicate(recs)
    parts = split(kept, by=a.by, holdout_generators=a.holdout_generators,
                  holdout_humanizers=a.holdout_humanizers, seed=a.seed)
    leaks = check_leakage(parts, a.by)
    if leaks:
        print("LEAKAGE:", *leaks, sep="\n  ")
        sys.exit(2)
    os.makedirs(a.out, exist_ok=True)
    manifest = {"version": a.version, "by": a.by, "seed": a.seed, "holdout_generators": a.holdout_generators,
                "holdout_humanizers": a.holdout_humanizers, "near_duplicates_removed": len(dropped), "files": {}}
    for name, rs in parts.items():
        path = os.path.join(a.out, f"{name}.jsonl")
        save_jsonl(rs, path)
        manifest["files"][name] = {"n": len(rs), "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()}
    open(os.path.join(a.out, "DATA_CARD.md"), "w").write(data_card(parts, a.version, len(dropped)) + "\n")
    json.dump(manifest, open(os.path.join(a.out, "manifest.json"), "w"), indent=2)
    print(json.dumps({k: v["n"] for k, v in manifest["files"].items()}), "| dropped:", len(dropped))


if __name__ == "__main__":
    main()
