"""Archive downloaded boundary/held-out runs into the repository; makes no model calls.

For each run in runs/heldout-20261107/collected/<run>/ (downloaded and checksum-verified by
scripts/Sync-CloudResults.ps1), verify every file against the run's published checksums.json,
then copy into V2 results/heldout-boundary-20261107/collections/<run>/:

* small JSON/CSV records and analysis tables unchanged;
* model/records.jsonl and inputs/*.jsonl as deterministic gzip (mtime 0), with the original
  SHA256 and size in RECEIPT.json so the exact bytes can be checked after decompression.

SQLite checkpoints, results.zip and analysis/analysis.json are derived or redundant and stay
in the private bucket. Invalid, blocked and error records are retained like valid ones.
"""
import argparse
import gzip
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "runs/heldout-20261107/collected"
TARGET = ROOT / "V2 results/heldout-boundary-20261107/collections"
SKIP = {"checkpoint.sqlite", "journal.sqlite", "results.zip", "analysis.json"}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def published(run_dir):
    data = json.loads((run_dir / "checksums.json").read_text(encoding="utf-8"))
    files = data.get("files", data)
    return {name: (value["sha256"] if isinstance(value, dict) else value) for name, value in files.items()}


def archive(run):
    src, dst = SOURCE / run, TARGET / run
    expected = published(src)
    mismatched = [name for name, digest in expected.items()
                  if (src / name).is_file() and sha(src / name) != digest]
    missing = [name for name in expected if not (src / name).is_file()]
    if mismatched or missing:
        raise SystemExit(f"{run}: checksum mismatch {mismatched[:3]} missing {missing[:3]}")
    if dst.exists():
        shutil.rmtree(dst)
    receipt = {"run_id": run, "published_checksums_verified": len(expected), "compressed": {}, "copied": {},
               "left_in_bucket": []}
    for path in sorted(p for p in src.rglob("*") if p.is_file()):
        rel = path.relative_to(src).as_posix()
        if path.name in SKIP:
            receipt["left_in_bucket"].append(rel)
            continue
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".jsonl":
            with open(path, "rb") as f, open(str(out) + ".gz", "wb") as raw, \
                    gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as z:
                shutil.copyfileobj(f, z)
            receipt["compressed"][rel] = {"sha256": sha(path), "bytes": path.stat().st_size,
                                          "gzip_sha256": sha(str(out) + ".gz")}
        else:
            shutil.copyfile(path, out)
            receipt["copied"][rel] = sha(path)
    (dst / "RECEIPT.json").write_text(json.dumps(receipt, indent=1) + "\n", encoding="utf-8")
    return {"run": run, "files": len(receipt["copied"]) + len(receipt["compressed"]),
            "verified": receipt["published_checksums_verified"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+")
    args = parser.parse_args()
    print(json.dumps([archive(run) for run in args.runs], indent=1))


if __name__ == "__main__":
    main()
