"""Verify a single-response GCS download before replacing the last good checkpoint."""
import argparse
import base64
from pathlib import Path
import sqlite3
import google_crc32c

p=argparse.ArgumentParser(description=__doc__);p.add_argument('--file',required=True);p.add_argument('--crc32c',required=True);p.add_argument('--size',required=True,type=int)
a=p.parse_args();path=Path(a.file)
if path.stat().st_size!=a.size:raise ValueError('Checkpoint byte length differs from the GCS response header')
c=google_crc32c.Checksum()
with path.open('rb') as f:
    for b in iter(lambda:f.read(4*1024*1024),b''):c.update(b)
if base64.b64encode(c.digest()).decode()!=a.crc32c:raise ValueError('Checkpoint CRC32C mismatch')
with sqlite3.connect(f'file:{path.resolve()}?mode=ro',uri=True) as db:
    if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Downloaded SQLite integrity failure')
    count=db.execute('SELECT COUNT(*) FROM results').fetchone()[0]
print(f'Verified downloaded checkpoint CRC32C, byte length and SQLite integrity: {count} recorded trials.')
