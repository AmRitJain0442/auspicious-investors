"""Preserve and verify the complete research workspace as split release assets.

Git metadata, installed environments, bytecode caches and this tool's own output
are excluded. All other files, including ignored raw working data, are retained.
Identical files use tar hard links; restore expands them into independent files.
No cloud calls or experiments are launched.
"""
import argparse
from collections import defaultdict
import datetime as dt
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile

REPO = Path(__file__).resolve().parents[1]
INDEX = REPO / 'research/publication/WORKSPACE_INDEX.json'
OUTPUT = REPO / 'runs/repository-publication'
PREFIX = 'Mahurat_Complete_Workspace.tar.gz.part'


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(4 * 1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))


class PartsWriter:
    def __init__(self, directory, limit):
        self.directory, self.limit = directory, limit
        self.stream, self.size, self.sha = None, 0, None
        self.parts = []

    def finish_part(self):
        if self.stream is not None:
            self.stream.close()
            self.parts.append({'name': self.path.name, 'bytes': self.size, 'sha256': self.sha.hexdigest()})
            print('Completed archive part', self.path.name, self.size, flush=True)
            self.stream = None

    def write(self, data):
        original = len(data)
        data = memoryview(data)
        while data:
            if self.stream is None:
                self.path = self.directory / (PREFIX + f'{len(self.parts)+1:03}')
                self.stream = self.path.open('xb')
                self.size, self.sha = 0, hashlib.sha256()
            count = min(len(data), self.limit - self.size)
            self.stream.write(data[:count])
            self.sha.update(data[:count])
            self.size += count
            data = data[count:]
            if self.size == self.limit:
                self.finish_part()
        return original

    def flush(self):
        if self.stream is not None:
            self.stream.flush()


class PartsReader(io.RawIOBase):
    def __init__(self, paths):
        self.paths = iter(paths)
        self.stream = None

    def readable(self):
        return True

    def readinto(self, buffer):
        while True:
            if self.stream is None:
                path = next(self.paths, None)
                if path is None:
                    return 0
                self.stream = path.open('rb')
            count = self.stream.readinto(buffer)
            if count:
                return count
            self.stream.close()
            self.stream = None

    def close(self):
        if self.stream is not None:
            self.stream.close()
        super().close()


def snapshot():
    workspace = REPO.parent
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if any(OUTPUT.glob(PREFIX + '*')):
        raise ValueError('Archive output already contains parts; use a fresh output directory')
    paths, excluded = [], []
    for current, directories, filenames in os.walk(workspace):
        current = Path(current)
        kept = []
        for name in sorted(directories):
            path = current / name
            if name in {'.git', '.venv', '__pycache__'} or path.resolve() == OUTPUT.resolve():
                excluded.append(path.relative_to(workspace).as_posix() + '/')
            else:
                kept.append(name)
        directories[:] = kept
        for name in sorted(filenames):
            path = current / name
            if name == '.git' or path.suffix == '.pyc' or path.resolve() == INDEX.resolve():
                excluded.append(path.relative_to(workspace).as_posix())
                continue
            if path.is_symlink():
                raise ValueError('Review a symlink before archiving: ' + str(path))
            paths.append(path)
    files, first_by_hash = [], {}
    groups = defaultdict(lambda: {'files': 0, 'bytes': 0})
    for index, path in enumerate(sorted(paths), 1):
        before = path.stat()
        sha = digest(path)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError('Workspace file changed while hashing: ' + str(path))
        name = path.relative_to(workspace).as_posix()
        first = first_by_hash.setdefault((sha, before.st_size), name)
        files.append({'path': name, 'bytes': before.st_size, 'sha256': sha,
                      'mtime_ns': before.st_mtime_ns, 'content_path': first})
        group = name.split('/')[0]
        groups[group]['files'] += 1
        groups[group]['bytes'] += before.st_size
        if index % 250 == 0:
            print('Inventoried', index, 'files', flush=True)
    output = PartsWriter(OUTPUT, 256 * 1024 * 1024)
    with gzip.GzipFile(filename='', mode='wb', fileobj=output, compresslevel=3, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as archive:
            for index, entry in enumerate(files, 1):
                path = workspace / entry['path']
                stat = path.stat()
                if (stat.st_size, stat.st_mtime_ns) != (entry['bytes'], entry['mtime_ns']):
                    raise ValueError('Workspace file changed after inventory: ' + entry['path'])
                item = archive.gettarinfo(str(path), arcname=entry['path'])
                item.uid = item.gid = 0
                item.uname = item.gname = ''
                if entry['content_path'] != entry['path']:
                    item.type, item.linkname, item.size = tarfile.LNKTYPE, entry['content_path'], 0
                    archive.addfile(item)
                else:
                    with path.open('rb') as source:
                        archive.addfile(item, source)
                if index % 250 == 0:
                    print('Archived', index, '/', len(files), 'files', flush=True)
    output.finish_part()
    report = {
        'created_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'source_revision': subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip(),
        'repository': 'SudoPanda2610/auspicious-investors',
        'release_tag': 'mahurat-complete-research-20261024',
        'release_url': 'https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-complete-research-20261024',
        'file_count': len(files), 'total_file_bytes': sum(e['bytes'] for e in files),
        'unique_content_files': len(first_by_hash),
        'unique_content_bytes': sum(size for _, size in first_by_hash),
        'compressed_bytes': sum(p['bytes'] for p in output.parts),
        'groups': dict(sorted(groups.items())), 'parts': output.parts, 'files': files,
        'excluded_metadata_and_caches': sorted(excluded),
        'scope': 'All research workspace files, including historical worktrees, reports, raw working journals, preparation files and render/build artifacts. Only Git metadata, installed environments, bytecode caches, this index itself and archive output are excluded. Publication receipts created after this snapshot remain in Git.'}
    write_json(INDEX, report)
    write_json(OUTPUT / 'WORKSPACE_INDEX.json', report)
    print('Workspace archive complete:', len(files), 'files,', len(output.parts), 'parts', flush=True)


def consume(parts_dir, index_path, destination=None):
    report = json.loads(index_path.read_text(encoding='utf-8'))
    paths = []
    for part in report['parts']:
        path = parts_dir / part['name']
        if path.stat().st_size != part['bytes'] or digest(path) != part['sha256']:
            raise ValueError('Archive part failed verification: ' + part['name'])
        paths.append(path)
    if destination is not None:
        destination = destination.resolve()
        destination.mkdir(parents=True, exist_ok=True)
        if any(destination.iterdir()):
            raise ValueError('Restore destination must be empty')
    entries = {e['path']: e for e in report['files']}
    seen = set()
    with io.BufferedReader(PartsReader(paths)) as stream:
        with tarfile.open(fileobj=stream, mode='r|gz') as archive:
            for item in archive:
                if item.name not in entries or item.name in seen:
                    raise ValueError('Unexpected or repeated archive entry: ' + item.name)
                entry = entries[item.name]
                target = None
                if destination is not None:
                    target = (destination / item.name).resolve()
                    if destination not in target.parents:
                        raise ValueError('Archive path escapes restore destination')
                    target.parent.mkdir(parents=True, exist_ok=True)
                if item.islnk():
                    if item.linkname not in seen or entries[item.linkname]['sha256'] != entry['sha256']:
                        raise ValueError('Invalid content link: ' + item.name)
                    if target is not None:
                        shutil.copyfile(destination / item.linkname, target)
                elif item.isfile():
                    sha, size = hashlib.sha256(), 0
                    source = archive.extractfile(item)
                    result = target.open('wb') if target is not None else None
                    try:
                        for block in iter(lambda: source.read(4 * 1024 * 1024), b''):
                            sha.update(block)
                            size += len(block)
                            if result is not None:
                                result.write(block)
                    finally:
                        if result is not None:
                            result.close()
                        source.close()
                    if sha.hexdigest() != entry['sha256'] or size != entry['bytes']:
                        raise ValueError('Archive content differs: ' + item.name)
                else:
                    raise ValueError('Unsupported archive entry type: ' + item.name)
                if target is not None:
                    os.chmod(target, item.mode)
                    os.utime(target, ns=(entry['mtime_ns'], entry['mtime_ns']))
                seen.add(item.name)
    if seen != entries.keys():
        raise ValueError('Missing archive entries')
    print('Verified all', len(seen), 'original file paths and exact content hashes', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['snapshot', 'verify', 'restore'])
    parser.add_argument('--parts-dir', type=Path, default=OUTPUT)
    parser.add_argument('--index', type=Path, default=INDEX)
    parser.add_argument('--destination', type=Path)
    args = parser.parse_args()
    if args.command == 'snapshot':
        snapshot()
    else:
        if args.command == 'restore' and args.destination is None:
            parser.error('restore requires --destination')
        consume(args.parts_dir, args.index, args.destination if args.command == 'restore' else None)
