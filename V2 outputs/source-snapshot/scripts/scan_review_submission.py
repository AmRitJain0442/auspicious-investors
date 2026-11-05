"""Scan a sealed review derivative using identities learned from private sources.

No files in the reviewed package are modified. Reports contain locations/counts,
not the author identifiers learned locally. This checks direct identifiers, not
whether distinctive scientific content can be linked to its authors.
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

from package_review_submission import MANIFEST, PrivacyTransform, sha, safe_member, write_json


def scan(directory, repo):
    import fitz

    root, repo = Path(directory).resolve(), Path(repo).resolve()
    campaign = json.loads((repo / "research/campaign.json").read_text())
    privacy = PrivacyTransform.discover(repo, campaign)
    manifest = json.loads((root / MANIFEST).read_text())
    paths = [MANIFEST, *manifest["files"]]
    counts = {"files": 0, "text_files": 0, "gzip_files": 0,
              "gzip_nonempty_lines": 0, "pdf_files": 0, "pdf_pages": 0, "pdf_links": 0}
    hits = []
    for name in paths:
        safe_member(name)
        path = root / name
        counts["files"] += 1
        if path.suffix.lower() == ".gz":
            counts["gzip_files"] += 1
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                for line_number, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    counts["gzip_nonempty_lines"] += 1
                    if privacy.scan(line):
                        hits.append({"file": name, "location": f"decompressed line {line_number}"})
        elif path.suffix.lower() == ".pdf":
            counts["pdf_files"] += 1
            with fitz.open(path) as document:
                if privacy.scan(json.dumps(document.metadata, ensure_ascii=False)):
                    hits.append({"file": name, "location": "PDF metadata"})
                if document.embfile_names():
                    hits.append({"file": name, "location": "embedded files require explicit separate review"})
                for number, page in enumerate(document, 1):
                    counts["pdf_pages"] += 1
                    if privacy.scan(page.get_text()):
                        hits.append({"file": name, "location": f"decoded PDF page {number}"})
                    links = page.get_links()
                    counts["pdf_links"] += len(links)
                    if privacy.scan(json.dumps(links, ensure_ascii=False, default=str)):
                        hits.append({"file": name, "location": f"PDF hyperlink/annotation page {number}"})
        else:
            try:
                text = path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                raise ValueError("Unrecognized binary artifact needs separate inspection: " + name)
            counts["text_files"] += 1
            if privacy.scan(text):
                hits.append({"file": name, "location": "decoded text"})
    return {
        "schema_version": 1, "passed": not hits,
        "anonymous_manifest_sha256": sha(root / MANIFEST),
        "scanner_sha256": sha(__file__),
        "privacy_policy_module_sha256": sha(repo / "scripts/package_review_submission.py"),
        "learned_first_party_identifier_count": len(privacy.sensitive_tokens) + len(privacy.revisions),
        "scanned": counts, "direct_identifier_hits": hits,
        "pdf_decoder": {"library": "PyMuPDF", "version": fitz.VersionBind},
        "scope": "Known first-party account/project/collector identities, local home paths and email contacts in all shipped decoded text, decompressed gzip lines, PDF text/metadata and hyperlink annotations. Official template support contact is permitted. No scientific content or artifact bytes were edited; distinctive study content may remain linkable. Human author review remains necessary.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True)
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    report = scan(args.directory, args.repo)
    write_json(args.out, report)
    print(json.dumps(report, indent=2))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
