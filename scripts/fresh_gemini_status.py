"""Read only this frozen campaign's private status objects; never expose the ADC token."""
import concurrent.futures
import datetime as dt
import json
from pathlib import Path
import shutil
import subprocess
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'V2 results/fresh-gemini-20261105'
OUTPUTS = ROOT / 'V2 outputs/fresh-gemini-20261105'


def main():
    campaign = json.loads((RESULTS / 'CAMPAIGN.json').read_text())
    executable = shutil.which('gcloud.cmd') or shutil.which('gcloud')
    token = subprocess.check_output([executable, 'auth', 'print-access-token', '--project=' + campaign['project']], text=True).strip()
    def get(run, filename):
        url = 'https://storage.googleapis.com/' + campaign['bucket'] + '/runs/' + run['run_id'] + '/' + filename
        request = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response), None
        except (urllib.error.URLError, TimeoutError) as error:
            return None, str(error)
    def read(run):
        status, error = get(run, 'status.json')
        progress, progress_error = (get(run, 'progress.json') if status and status.get('state') == 'running' else (None, None))
        return {'run_id': run['run_id'], 'status': status, 'progress': progress,
                'read_error': error, 'progress_read_error': progress_error}
    def write(path, data):
        temporary = path.with_suffix(path.suffix + '.tmp')
        temporary.write_bytes((json.dumps(data, indent=2) + '\n').encode())
        temporary.replace(path)
    folder = OUTPUTS / 'status'
    folder.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(read, [*campaign['runs'], *campaign['smoke_runs']]))
    for row in rows:
        for key, suffix in [('status', ''), ('progress', '-progress')]:
            if row[key] is not None:
                write(folder / (row['run_id'] + suffix + '.json'), row[key])
    write(OUTPUTS / 'latest-status-batch.json', {'read_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'runs': rows})
    for row in rows:
        status, progress = row['status'] or {}, row['progress'] or {}
        print(row['run_id'], status.get('state', 'not_yet_published'), progress.get('stored', status.get('summary', {}).get('stored', status.get('summary', {}).get('recorded'))))


if __name__ == '__main__':
    main()
