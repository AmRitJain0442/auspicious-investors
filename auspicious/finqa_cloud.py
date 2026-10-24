"""Detached, fixed-roster FinQA capability control with ADC and durable checkpoints."""
import argparse
from collections import Counter
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import time
import zipfile

from .budget import BudgetLedger
from .cloud import Checkpoint, estimate_cost, upload_tree
from .core import atomic_text, canonical, digest, read_jsonl, strict_json
from .finqa import build_trials, normalize, SCHEMA
from .gemini import GeminiProvider
from .protocol import runtime_identity


def collect(trials, output, provider, protocol_sha256, checkpoint):
    """Bound in-flight work, preserve every outcome, and refuse a changed resume."""
    output=Path(output);output.mkdir(exist_ok=True,parents=True)
    runtime=runtime_identity()
    binding={"runtime":runtime,"provider_identity":provider.identity,"protocol_sha256":protocol_sha256,
             "kind":"finqa_execution_control","planned_roster_sha256":digest(trials)}
    fingerprint=digest(binding)
    with sqlite3.connect(output/'journal.sqlite') as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS results (trial_id TEXT PRIMARY KEY,status TEXT NOT NULL,record TEXT NOT NULL)')
        prior=db.execute("SELECT value FROM metadata WHERE key='fingerprint'").fetchone()
        if prior and prior[0]!=fingerprint:raise ValueError('FinQA collection fingerprint changed')
        if not prior:
            db.execute('INSERT INTO metadata VALUES (?,?)',('fingerprint',fingerprint))
            db.execute('INSERT INTO metadata VALUES (?,?)',('manifest',canonical(binding)))
            db.commit()
        atomic_text(output/'manifest.json',json.dumps(binding,indent=2)+'\n')
        done={r[0] for r in db.execute('SELECT trial_id FROM results')}
        pending=[t for t in trials if t['trial_id'] not in done]
        def generate(trial):
            start=time.monotonic();timestamp=dt.datetime.now(dt.timezone.utc).isoformat()
            try:result=normalize(provider.generate_trial(trial),trial)
            except Exception as exc:
                result={'status':'error','raw_text':'','payload':None,'execution_valid':False,'execution_match':False,
                        'error':'Provider exception: '+type(exc).__name__,'usage':{},'attempts':1}
            result.update(started_at=timestamp,elapsed_seconds=time.monotonic()-start)
            return {'trial':trial,'result':result,'collection':{**binding,'fingerprint':fingerprint}}
        checkpoint(db,output,force=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            iterator=iter(pending);futures={}
            for trial in list(itertools_islice(iterator,6)):
                futures[pool.submit(generate,trial)]=trial['trial_id']
            while futures:
                ready,_=concurrent.futures.wait(futures,return_when=concurrent.futures.FIRST_COMPLETED)
                for f in ready:
                    futures.pop(f);r=f.result()
                    db.execute('INSERT INTO results VALUES (?,?,?)',(r['trial']['trial_id'],r['result']['status'],canonical(r)))
                    db.commit();checkpoint(db,output)
                    trial=next(iterator,None)
                    if trial is not None:futures[pool.submit(generate,trial)]=trial['trial_id']
        checkpoint(db,output,force=True)
        with (output/'records.jsonl').open('w',encoding='utf-8') as stream:
            for row in db.execute('SELECT record FROM results ORDER BY trial_id'):stream.write(row[0]+'\n')
    return read_jsonl(output/'records.jsonl')


def itertools_islice(iterator,n):
    import itertools
    return itertools.islice(iterator,n)


def run_cloud(bucket_name,run_id,directory='/work'):
    from google.cloud import storage
    from google.api_core.exceptions import PreconditionFailed
    import re
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,100}',run_id):raise ValueError('Invalid run ID')
    bucket=storage.Client().bucket(bucket_name);prefix='runs/'+run_id
    raw=bucket.blob(prefix+'/run.json').download_as_bytes();spec=strict_json(raw.decode())
    spec_hash=hashlib.sha256(raw).hexdigest()
    if os.environ.get('AUSPICIOUS_SOURCE_REVISION') and spec['source_revision']!=os.environ['AUSPICIOUS_SOURCE_REVISION']:
        raise ValueError('Source/image mismatch')
    status=bucket.blob(prefix+'/status.json')
    if status.exists():
        previous=strict_json(status.download_as_text())
        if previous['spec_sha256']!=spec_hash:raise ValueError('FinQA specification changed')
        if previous['state'] in {'completed','completed_with_errors'}:return previous
    owner=os.environ.get('CLOUD_RUN_EXECUTION','local-finqa')
    lease=bucket.blob(prefix+'/lease.json')
    try:lease.upload_from_string(canonical({'owner':owner}),if_generation_match=0,content_type='application/json')
    except PreconditionFailed:raise ValueError('Another FinQA execution owns this run') from None
    root=Path(directory);root.mkdir(parents=True,exist_ok=True)
    state={'state':'running','run_id':run_id,'spec_sha256':spec_hash,'execution':owner,'model':spec['model'],
           'project':spec['project'],'bucket':bucket_name,'container_image':spec.get('container_image'),
           'source_revision':spec['source_revision'],'started_at':dt.datetime.now(dt.timezone.utc).isoformat()}
    try:
        status.upload_from_string(canonical(state),content_type='application/json')
        inputs=root/'inputs';inputs.mkdir(exist_ok=True)
        plan=canonical(spec['collection_plan'])+'\n'
        atomic_text(inputs/'collection-plan.json',plan);atomic_text(inputs/'run.json',raw.decode())
        summary=build_trials(spec['dataset_path'],inputs/'trials.jsonl',spec.get('items',200))
        atomic_text(root/'design-summary.json',json.dumps(summary,indent=2)+'\n')
        trials=read_jsonl(inputs/'trials.jsonl')
        provider=GeminiProvider(spec['model'],project=spec['project'],**spec['generation'])
        provider.generation['responseSchema']=SCHEMA
        model=root/'model';model.mkdir(exist_ok=True)
        snapshot=bucket.blob(prefix+'/checkpoint.sqlite')
        if snapshot.exists():snapshot.download_to_filename(str(model/'journal.sqlite'))
        completed=set()
        if (model/'journal.sqlite').exists():
            with sqlite3.connect(model/'journal.sqlite') as db:completed={r[0] for r in db.execute('SELECT trial_id FROM results')}
        pending=[t for t in trials if t['trial_id'] not in completed]
        ledger=BudgetLedger(bucket.blob(prefix+'/budget-ledger.json'),root/'budget-ledger.json',spec_hash,spec['model_budget_usd'])
        if pending:ledger.reserve(pending,estimate_cost(pending,spec)['model_cost_upper_bound_usd'])
        # Never bulk-upload the live budget ledger: that would change its remote
        # generation outside BudgetLedger and invalidate settlement preconditions.
        upload_tree(bucket,prefix+'/inputs',inputs)
        bucket.blob(prefix+'/design-summary.json').upload_from_filename(str(root/'design-summary.json'))
        records=collect(trials,model,provider,hashlib.sha256(plan.encode()).hexdigest(),Checkpoint(bucket,prefix))
        if len(records)!=len(trials) or {r['trial']['trial_id'] for r in records}!={t['trial_id'] for t in trials}:
            raise ValueError('FinQA output does not account for the full original trial roster')
        if pending:
            ids={t['trial_id'] for t in pending};ledger.settle([r for r in records if r['trial']['trial_id'] in ids],spec,estimate_cost)
        counts=dict(Counter(r['result']['status'] for r in records))
        metrics={'planned':len(trials),'recorded':len(records),'counts':counts,
                 'execution_correct':sum(r['result'].get('execution_match',False) for r in records),
                 'execution_valid':sum(r['result'].get('execution_valid',False) for r in records)}
        metrics['execution_accuracy']=metrics['execution_correct']/len(trials)
        metrics['metric_scope']='Deterministic public 200-item subset; five-decimal execution answer matching; no program equivalence or population interval'
        atomic_text(root/'benchmark-summary.json',json.dumps(metrics,indent=2)+'\n')
        state.update(state='completed' if all(r['result']['status']=='ok' for r in records) else 'completed_with_errors',
                     summary=metrics,budget_ledger=ledger.state,finished_at=dt.datetime.now(dt.timezone.utc).isoformat())
        hashes={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*')
                if p.is_file() and not p.name.endswith(('-wal','-shm'))}
        atomic_text(root/'checksums.json',json.dumps(hashes,indent=2)+'\n')
        with zipfile.ZipFile(root/'results.zip','w',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(root.rglob('*')):
                if p.is_file() and p.name!='results.zip' and not p.name.endswith(('-wal','-shm')):z.write(p,p.relative_to(root))
        upload_tree(bucket,prefix,root);status.upload_from_string(canonical(state),content_type='application/json')
        print(canonical(state),flush=True);return state
    except BaseException as exc:
        state.update(state='failed',error_type=type(exc).__name__,finished_at=dt.datetime.now(dt.timezone.utc).isoformat())
        status.upload_from_string(canonical(state),content_type='application/json');raise
    finally:lease.delete(if_generation_match=lease.generation)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bucket',required=True);p.add_argument('--run-id',required=True)
    a=p.parse_args();run_cloud(a.bucket,a.run_id)


if __name__=='__main__':main()
