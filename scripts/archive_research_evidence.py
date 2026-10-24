"""Commit-ready, deterministic gzip snapshots of verified local raw experiment data.

No cloud mutations, model calls, Git operations or interpretation. Partial data
retain planned denominators. Native Windows Git can commit the generated files.
"""
import argparse
from collections import Counter
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile


def canonical(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()


def jsonl(path):
    with Path(path).open(encoding='utf-8-sig') as f:
        for line in f:
            if line.strip():yield json.loads(line)


def compress(source,target):
    fd,tmp=tempfile.mkstemp(dir=target.parent,prefix='.gzip-');os.close(fd)
    try:
        with open(tmp,'wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0,compresslevel=6) as out,open(source,'rb') as inp:
            shutil.copyfileobj(inp,out)
        os.replace(tmp,target)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def archive(run_dir,output_root,cache_root):
    run=Path(run_dir);name=run.name
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,100}',name):raise ValueError('Unsafe run ID')
    cache=Path(cache_root)/name
    roster=next((p for p in [run/'inputs/trials.jsonl',cache/'trials.jsonl'] if p.exists()),None)
    if roster is None:return None
    source=next((p for p in [run/'model/records.jsonl',cache/'checkpoint.sqlite',run/'recovery-20261024/checkpoint.sqlite'] if p.exists()),None)
    if source is None:return None
    expected={t['trial_id']:hashlib.sha256(canonical(t).encode()).hexdigest() for t in jsonl(roster)}
    out=Path(output_root)/name;out.mkdir(parents=True,exist_ok=True)
    old=json.loads((out/'snapshot.json').read_text()) if (out/'snapshot.json').exists() else {}
    connection=None
    if source.suffix=='.sqlite':
        connection=sqlite3.connect(f'file:{source.resolve()}?mode=ro',uri=True)
        if connection.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Checkpoint integrity failure')
        iterator=(json.loads(row[0]) for row in connection.execute('SELECT record FROM results ORDER BY trial_id'))
    else:iterator=jsonl(source)
    counts=Counter();models=Counter();revisions=Counter();usage=Counter();seen=set();latest='';raw_hash=hashlib.sha256()
    fd,tmp=tempfile.mkstemp(dir=out,prefix='.records-');os.close(fd)
    try:
        with open(tmp,'wb') as file,gzip.GzipFile(filename='',mode='wb',fileobj=file,mtime=0,compresslevel=6) as z:
            for record in iterator:
                trial,result=record['trial'],record['result'];ident=trial['trial_id']
                if ident in seen or ident not in expected:raise ValueError('Duplicate or unknown original trial')
                if hashlib.sha256(canonical(trial).encode()).hexdigest()!=expected[ident]:raise ValueError('Record differs from exact original trial')
                if hashlib.sha256(trial['prompt'].encode()).hexdigest()!=trial['prompt_sha256']:raise ValueError('Prompt hash mismatch')
                seen.add(ident);counts[result['status']]+=1;models[str(result.get('model_version'))]+=1
                revisions[str(record.get('collection',{}).get('runtime',{}).get('git_revision'))]+=1
                latest=max(latest,result.get('started_at',''))
                for k in ['promptTokenCount','candidatesTokenCount','thoughtsTokenCount','totalTokenCount']:
                    usage[k]+=result.get('usage',{}).get(k,0)
                raw=(canonical(record)+'\n').encode();raw_hash.update(raw);z.write(raw)
        if len(seen)<old.get('recorded_trials',0):
            print('Preserving newer verified evidence instead of regressing:',name,flush=True)
            return old
        os.replace(tmp,out/'records.jsonl.gz')
    finally:
        if connection is not None:connection.close()
        if os.path.exists(tmp):os.unlink(tmp)
    roster_sha=sha(roster)
    if old.get('original_roster_sha256')!=roster_sha or not (out/'trials.jsonl.gz').exists():
        compress(roster,out/'trials.jsonl.gz')
    summary={'run_id':name,'planned_trials':len(expected),'recorded_trials':len(seen),'roster_complete':len(seen)==len(expected),
        'counts':dict(counts),'schema_valid_fraction_of_recorded':counts['ok']/len(seen) if seen else None,
        'raw_records_sha256':raw_hash.hexdigest(),'compressed_records_sha256':sha(out/'records.jsonl.gz'),
        'original_roster_sha256':roster_sha,'compressed_roster_sha256':sha(out/'trials.jsonl.gz'),
        'collector_revisions':dict(revisions),'observed_model_versions':dict(models),'usage_recorded':dict(usage),
        'latest_request_started_at':latest,'original_roster_verified':True,
        'scope':'Complete collection' if len(seen)==len(expected) else 'Partial collection; no final result claim'}
    if old.get('raw_records_sha256')==summary['raw_records_sha256']:summary['archived_at_utc']=old.get('archived_at_utc')
    else:summary['archived_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
    (out/'snapshot.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    for filename in ['run.json','status.json','download-complete.json','checksums.json',
                     'budget-ledger.json','design-summary.json','benchmark-summary.json']:
        if (run/filename).exists():shutil.copy2(run/filename,out/filename)
    for filename in ['manifest.json','summary.json']:
        if (run/'model'/filename).exists():shutil.copy2(run/'model'/filename,out/('collection-'+filename))
    for filename in ['status.json','progress.json']:
        if (cache/filename).exists():shutil.copy2(cache/filename,out/('last-observed-cloud-'+filename))
    if (cache/'cloud-snapshot-object.json').exists():shutil.copy2(cache/'cloud-snapshot-object.json',out/'cloud-snapshot-object.json')
    recovery=run/'recovery-20261024'
    if name=='vertex-flash-full-20261024' and recovery.exists():
        recovery_out=out/'recovery';recovery_out.mkdir(exist_ok=True)
        for filename in ['verification.json','resume-verification.json','failed-execution.json',
                         'original-job.json','budget-ledger.json','progress.json','resumed-execution-submission.json']:
            if (recovery/filename).exists():shutil.copy2(recovery/filename,recovery_out/filename)
        if (recovery/'records.jsonl').exists():
            old_raw_sha=sha(recovery/'records.jsonl');archive_path=recovery_out/'ARCHIVE.json'
            prior=json.loads(archive_path.read_text()) if archive_path.exists() else {}
            if prior.get('original_raw_sha256') not in [None,old_raw_sha]:raise ValueError('Frozen recovery export changed')
            old_gzip=recovery_out/'records.jsonl.gz'
            if not old_gzip.exists():compress(recovery/'records.jsonl',old_gzip)
            archive_path.write_text(json.dumps({'original_raw_sha256':old_raw_sha,
                'compressed_sha256':sha(old_gzip),'scope':'Exact recovered pre-resume JSONL export, separately retained for final comparison'},indent=2)+'\n')
    inputs_out=out/'inputs';inputs_out.mkdir(exist_ok=True)
    for filename in ['collection-plan.json','design.json','run.json','stimuli.json']:
        if (run/'inputs'/filename).exists():shutil.copy2(run/'inputs'/filename,inputs_out/filename)
    review=run/'inputs/trials.jsonl.review.json'
    if review.exists():compress(review,inputs_out/'trials.review.json.gz')
    if name=='validation-transfer-20261024':
        # The deployed legacy collector copied the default stimuli file under its
        # generic name, despite correctly building the new roster from data_path.
        # Preserve that original artifact and supply/hash the actual frozen data.
        actual=Path(__file__).resolve().parents[1]/'data/transfer-stimuli.json'
        plan=json.loads((Path(__file__).resolve().parents[1]/'research/protocols/transfer-plan.json').read_text())
        if sha(actual)!=plan['data_sha256']:raise ValueError('Frozen transfer source file changed')
        first=next(jsonl(roster))
        if hashlib.sha256(canonical(json.loads(actual.read_text())).encode()).hexdigest()!=first['data_sha256']:
            raise ValueError('Transfer roster does not bind the actual stimulus data')
        shutil.copy2(actual,inputs_out/'actual-stimuli.json')
        (inputs_out/'MATERIAL_PROVENANCE.json').write_text(json.dumps({'actual_stimuli_sha256':sha(actual),
            'actual_canonical_data_sha256':first['data_sha256'],'source_collector_revision':'ebc87d3',
            'note':'The legacy inputs/stimuli.json file is the original default-data copy; actual-stimuli.json is the correct protocol-bound transfer corpus. Original artifacts are retained.'},indent=2)+'\n')
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--results-root',required=True);p.add_argument('--output-root',required=True);p.add_argument('--cache-root',required=True)
    p.add_argument('--run-id',action='append',default=[]);a=p.parse_args()
    root=Path(a.results_root);out=Path(a.output_root);out.mkdir(parents=True,exist_ok=True)
    rows=[]
    # Running studies may exist only in the verified checkpoint cache until the
    # terminal export is downloaded. Include them and previously archived runs,
    # rather than silently omitting their evidence from local Git.
    available=set()
    for directory in [root,Path(a.cache_root),out]:
        if directory.exists():available.update(d.name for d in directory.iterdir() if d.is_dir())
    for name in a.run_id or sorted(available):
        result=archive(root/name,out,a.cache_root)
        if result is None and (out/name/'snapshot.json').exists():
            result=json.loads((out/name/'snapshot.json').read_text())
        if result:rows.append(result);print(name,result['recorded_trials'],'/',result['planned_trials'],result['counts'],flush=True)
    (out/'INDEX.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
