"""Check LaTeX result values against their original CSV/manifest references."""
import csv
import json
from pathlib import Path
import re

from analyze_validation_campaign import sha


def main():
    repo=Path(__file__).resolve().parents[1];paper=repo/'research/paper'
    analysis_dir=repo/'research/tables/final';manifest_file=analysis_dir/'ANALYSIS_MANIFEST.json'
    manifest=json.loads(manifest_file.read_text());generated=paper/'generated'
    trace_file=generated/'CLAIM_TRACE.json';trace=json.loads(trace_file.read_text())
    if not manifest.get('all_planned_rosters_accounted_for') or trace['analysis_manifest_sha256']!=sha(manifest_file):
        raise ValueError('Claim trace is not bound to the completed analysis')
    tables={}
    def pointer(path,default=None):
        item=manifest
        for part in path.strip('/').split('/'):
            if part not in item:
                if default is not None:return default
                raise ValueError('Missing manifest field: '+path)
            item=item[part]
        return item
    for key,entry in trace['values'].items():
        source=entry['source'];path=analysis_dir/source['file']
        if sha(path)!=source['sha256']:raise ValueError('Claim source changed: '+key)
        if source['file'].endswith('.csv'):
            if source['file'] not in tables:
                tables[source['file']]=list(csv.DictReader(path.open(encoding='utf-8-sig')))
            row=tables[source['file']][source['row_index_zero_based']]
            if not all(row[k]==str(v) for k,v in source['filters'].items()):raise ValueError('Claim filter mismatch: '+key)
            value=row[source['field']]
        elif source.get('operation')=='sum':value=sum(pointer(p) for p in source['json_pointers'])
        else:value=pointer(source['json_pointer'],source.get('default_when_absent'))
        if float(value)!=float(entry['raw_value']):raise ValueError('Claim numeric value changed: '+key)
        number=float(value)*entry['scale']
        display=format(number,('+' if entry['signed'] else '')+(',' if entry['decimals']==0 else '')+'.'+str(entry['decimals'])+'f')
        if float(display.replace(',',''))==0:display=display.lstrip('+-')
        if display!=entry['display']:raise ValueError('Displayed rounding/scaling mismatch: '+key)
    for name,want in trace['files'].items():
        if sha(generated/name)!=want:raise ValueError('Generated number/table source changed: '+name)
    definitions=re.findall(r'\\csname result@([^\\]+)\\endcsname\{([^}]+)\}',(generated/'numbers.tex').read_text())
    if dict(definitions)!={k:e['display'] for k,e in trace['values'].items()}:
        raise ValueError('LaTeX result definitions differ from audited trace')
    used=set()
    for source in paper.rglob('*.tex'):
        used.update(re.findall(r'\\val\{([^}]+)\}',source.read_text()))
    undefined=used-trace['values'].keys()
    if undefined:raise ValueError('Undefined result keys in LaTeX: '+str(sorted(undefined)))
    for name,snapshot in manifest['input_snapshots'].items():
        if sum(snapshot['counts'].values())!=snapshot['recorded_trials'] or snapshot['recorded_trials']!=snapshot['planned_trials']:
            raise ValueError('Invalid/failed outputs were dropped from the reported denominator: '+name)
    report={'passed':True,'analysis_manifest_sha256':sha(manifest_file),'claim_trace_sha256':sha(trace_file),
        'validator_sha256':sha(__file__),'numeric_values_checked':len(trace['values']),'referenced_keys_checked':len(used),
        'scope':'Numeric source/scaling/rounding/LaTeX-key checks. Narrative interpretation, citation relevance and visual layout still require separate review.'}
    (generated/'CLAIM_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
