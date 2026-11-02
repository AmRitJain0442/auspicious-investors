"""Create and verify a complete coauthor handoff, preserving original file bytes.

The archive contains every tracked repository file at the recorded commit plus
the fixed anonymous submission ZIP. It is a coauthor copy with authentic private
provenance, not an anonymous submission. No collection or analysis is launched.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile

PREFIX = 'Mahurat_Coauthor_Review'
CHUNK = 4 * 1024 * 1024
STORED = {'.gz', '.zip', '.png'}
SECRETS = re.compile(
    rb'-----BEGIN(?: RSA| EC| OPENSSH)? PRIVATE KEY-----|'
    rb'AIza[0-9A-Za-z_-]{35}|gh[pousr]_[0-9A-Za-z]{30,}|'
    rb'github_pat_[0-9A-Za-z_]{50,}|(?:AKIA|ASIA)[A-Z0-9]{16}|'
    rb'"refresh_token"\s*:\s*"[A-Za-z0-9_./-]{30,}"')


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(CHUNK), b''):
            digest.update(data)
    return digest.hexdigest()


def safe_name(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or '..' in path.parts or '\\' in name or ':' in name or path.as_posix() != name:
        raise ValueError('Unsafe archive path: ' + name)
    return path


def write_json(path, value):
    Path(path).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def scan_credentials(path):
    if path.name.lower() in {'.env', 'application_default_credentials.json', 'credentials.json'} or path.suffix.lower() in {'.pem', '.key', '.p12', '.pfx'}:
        raise ValueError('Credential-material filename requires review: ' + str(path))
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rb') as stream:
        tail = b''
        for data in iter(lambda: stream.read(CHUNK), b''):
            if SECRETS.search(tail + data):
                raise ValueError('Credential-like material requires review: ' + str(path))
            tail = data[-1024:]


def verify(archive):
    with zipfile.ZipFile(archive) as bundle:
        names = bundle.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate ZIP members')
        for name in names:
            safe_name(name)
        manifest_name = PREFIX + '/MANIFEST.json'
        manifest = json.loads(bundle.read(manifest_name))
        expected = {PREFIX + '/' + name for name in manifest['files']} | {manifest_name}
        if set(names) != expected:
            raise ValueError('Archive membership differs from manifest')
        for name, entry in manifest['files'].items():
            safe_name(name)
            digest, size = hashlib.sha256(), 0
            with bundle.open(PREFIX + '/' + name) as stream:
                for data in iter(lambda: stream.read(CHUNK), b''):
                    digest.update(data)
                    size += len(data)
            if size != entry['bytes'] or digest.hexdigest() != entry['sha256']:
                raise ValueError('Archived file changed: ' + name)
        return {'passed': True, 'files_checked': len(manifest['files']),
                'repository_files_checked': manifest['repository_file_count'],
                'source_commit': manifest['source_commit'],
                'manifest_sha256': hashlib.sha256(bundle.read(manifest_name)).hexdigest(),
                'scope': 'Every ZIP member read and matched by size and SHA256; ZIP CRC also checked during decompression.'}


def build(repo, anonymous, output):
    repo, anonymous, output = Path(repo).resolve(), Path(anonymous).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Use a new archive filename; an existing delivery is never overwritten')
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=repo).strip():
        raise ValueError('Commit repository changes before capturing the coauthor snapshot')
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo).decode().strip()
    tracked = [p for p in subprocess.check_output(['git', 'ls-files', '-z'], cwd=repo).decode().split('\0') if p]
    receipt = json.loads((repo / 'research/submission/ANONYMOUS_PACKAGE.json').read_text(encoding='utf-8'))
    if anonymous.stat().st_size != receipt['archive']['bytes'] or sha(anonymous) != receipt['archive']['sha256']:
        raise ValueError('Anonymous ZIP differs from its fixed, verified receipt')
    for path in tracked:
        source = repo / path
        if source.is_symlink() or not source.is_file() or not source.resolve().is_relative_to(repo):
            raise ValueError('Nonregular repository member: ' + path)
        scan_credentials(source)
    print(f'Credential scan passed; packaging all {len(tracked)} tracked files.', flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    entries = {}
    edition = 'research/authored' if (repo / 'research/authored/BUILD_VALIDATION.json').exists() else 'research/submission'
    validation = json.loads((repo / edition / 'BUILD_VALIDATION.json').read_text(encoding='utf-8'))
    if not validation.get('passed'):
        raise ValueError('The selected paper edition has not passed its build checks')
    documents = {d['file']: d for d in validation['documents']}
    for name in ['Mahurat_Manuscript.pdf', 'Mahurat_Supplement.pdf']:
        if sha(repo / edition / name) != documents[name]['sha256']:
            raise ValueError('Paper differs from its selected-edition build receipt: ' + name)
    names = validation.get('authors', [])
    if edition == 'research/authored' and names != ['Arnav Panda', 'Amrit Lahari']:
        raise ValueError('Named author edition does not match the supplied author order')
    main_pages = documents['Mahurat_Manuscript.pdf']['page_count']
    supplement_pages = documents['Mahurat_Supplement.pdf']['page_count']
    author_line = 'Authors: **' + ' and '.join(names) + '**.\n\n' if names else ''
    figures_path = edition + '/figures/Research_Figures.pdf' if edition == 'research/authored' else 'research/figures/final/Research_Figures.pdf'
    if edition == 'research/authored':
        audit = validation['native_vector_figures']
        if not audit['all_16_figures_native_vectors'] or sha(repo / figures_path) != audit['figure_book_sha256']:
            raise ValueError('The named research figure book differs from its vector audit')
    sources = [('repository/' + name, repo / name, 'Exact tracked repository file') for name in tracked]
    sources += [(name, repo / source, 'Convenience copy; canonical source is also retained in repository/') for name, source in [
        ('Manuscript.pdf', edition + '/Mahurat_Manuscript.pdf'),
        ('Supplement.pdf', edition + '/Mahurat_Supplement.pdf'),
        ('Figures.pdf', figures_path)]]
    sources.append((anonymous.name, anonymous, 'Exact fixed anonymous submission artifact'))
    readme = f'''# MAHURAT: complete coauthor review package

{author_line}Start with **Manuscript.pdf** ({main_pages} pages including references), then
**Supplement.pdf** ({supplement_pages} pages). **Figures.pdf** contains all sixteen figures.
These convenience PDFs come from `{edition}/`. The named research edition uses
native TikZ/PGFPlots and Matplotlib vector figures; no HTML or browser rendering.

## What is included

`repository/` contains **every one of the {len(tracked)} tracked files** at source
commit `{head}`: editable LaTeX/vector/plot sources, all 47,352 original scientific
observations and trial rosters, failures, 27 result tables, protocols, collector
source ZIPs, audits, references, test/verification records, supplied review inputs,
earlier reports and the complete researcher guide. No current tracked file was
left out. Open `repository/GUIDE.md` for the full map and
`repository/research/review-response/RESPONSE.md` for the publishability response.

`{anonymous.name}` is the already verified, self-contained anonymous submission
copy, included unchanged. Its SHA256 is `{receipt['archive']['sha256']}`.
This outer coauthor package also contains authentic identifying provenance; use
the nested anonymous copy for blinded external review.

## Review status

All 27 frozen CSVs reproduced byte-for-byte from 47,352 observations, and the
final implementation passed 234 offline tests. Both documents rebuilt from the
anonymous ZIP. Existing results and prior deliveries were preserved.

Please review the baseline-information interpretation, assigned client
preferences and timing permission; exact cohort restrictions; contribution
relative to prior work; and the stated limitations. Language findings remain
provisional. Independent material-review records, affiliations,
funding/conflicts and AI-assistance declarations still need author sign-off.
Ordering/graded-cost/fresh-context/additional-family experiments are proposed,
not reported as completed. No external submission or acceptance is implied.

## Verify or reproduce

Before opening files, Python can verify the original ZIP without extracting it:

```text
python repository/scripts/package_coauthor_review.py verify --archive PATH_TO_ZIP
```

The verifier reads every member and checks its size, SHA256 and ZIP CRC. Python's
standard library is sufficient. Scientific reanalysis is separately documented
in `repository/research/reproducibility/REPRODUCE.md` and
`repository/research/submission/README.md`; it requires POSIX Python (WSL on
Windows), makes no provider calls and does not need credentials. Opening PDFs
does not run any code. No results were recollected while making this ZIP.

## Archive scope

Git administrative databases, installed environments, bytecode caches, temporary
build directories and duplicate sibling worktrees are excluded. Historical bulk
workspace files remain separately preserved in the original workspace release;
the index and restore guide are in `repository/research/publication/`. All current
scientific raw data and all current tracked files are included here. The Git
commit is recorded above; the archive is not a Git database.

`MANIFEST.json` records every included file's size and SHA256. The outer archive's
SHA256 and verification receipt are written beside it after sealing, since a ZIP
cannot contain its own final checksum.
'''.encode('utf-8')
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as bundle:
        for name, source, purpose in sources:
            safe_name(name)
            digest, size = hashlib.sha256(), 0
            info = zipfile.ZipInfo(PREFIX + '/' + name, date_time=(2026, 11, 2, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED if source.suffix in STORED else zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            with source.open('rb') as original, bundle.open(info, 'w', force_zip64=True) as target:
                for data in iter(lambda: original.read(CHUNK), b''):
                    digest.update(data)
                    size += len(data)
                    target.write(data)
            entries[name] = {'bytes': size, 'sha256': digest.hexdigest(), 'purpose': purpose}
        bundle.writestr(PREFIX + '/README_START_HERE.md', readme)
        entries['README_START_HERE.md'] = {'bytes': len(readme), 'sha256': hashlib.sha256(readme).hexdigest(), 'purpose': 'Coauthor reading order, scope and research status'}
        manifest = {'schema_version': 1, 'kind': 'Complete coauthor review; authentic private provenance included',
                    'source_commit': head, 'created_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                    'repository_file_count': len(tracked), 'scientific_observations': 47352,
                    'paper_edition': edition, 'authors': names,
                    'frozen_csvs': 27, 'files': entries,
                    'excluded': ['Git administrative database', 'installed environments and caches', 'ignored transient builds', 'duplicate sibling/historical bulk workspaces; retained in the separate workspace release']}
        bundle.writestr(PREFIX + '/MANIFEST.json', json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8') + b'\n')
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo).decode().strip() != head or subprocess.check_output(['git', 'status', '--porcelain'], cwd=repo).strip():
        raise ValueError('Repository changed while packaging; do not distribute this archive')
    for name, source, _ in sources:
        if source.stat().st_size != entries[name]['bytes'] or sha(source) != entries[name]['sha256']:
            raise ValueError('Input changed while packaging: ' + name)
    print('Archive built; reading every member to verify its content.', flush=True)
    checked = verify(output)
    report = {'passed': True, 'archive': output.name, 'bytes': output.stat().st_size,
              'sha256': sha(output), 'verification': checked, 'new_model_calls': 0,
              'scientific_files_edited': False, 'credential_material_scan_passed': True,
              'paper_edition': edition, 'authors': names,
              'main_pdf_pages': main_pages, 'supplement_pdf_pages': supplement_pages}
    write_json(output.with_suffix('.json'), report)
    output.with_suffix('.sha256').write_text(report['sha256'] + '  ' + output.name + '\n', encoding='utf-8', newline='\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    creator = commands.add_parser('build')
    creator.add_argument('--repo', default=str(Path(__file__).resolve().parents[1]))
    creator.add_argument('--anonymous', required=True)
    creator.add_argument('--out', required=True)
    checker = commands.add_parser('verify')
    checker.add_argument('--archive', required=True)
    args = parser.parse_args()
    result = build(args.repo, args.anonymous, args.out) if args.command == 'build' else verify(args.archive)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
