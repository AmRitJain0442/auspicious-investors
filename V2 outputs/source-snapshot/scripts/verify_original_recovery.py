"""Verify the terminal full study retained all 14,800 pre-recovery records exactly."""
import argparse
import gzip
import json
from pathlib import Path

from analyze_validation_campaign import read_gz,sha,verify_inputs
from auspicious.core import canonical


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recovered-records');a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    folder=root/'research/evidence/vertex-flash-full-20261024'
    snapshot,roster,records=verify_inputs(folder,28800)
    final={r['trial']['trial_id']:canonical(r) for r in records}
    old_path=Path(a.recovered_records) if a.recovered_records else folder/'recovery/records.jsonl.gz'
    seen=set();opener=gzip.open if old_path.suffix=='.gz' else open
    with opener(old_path,'rt',encoding='utf-8-sig') as f:
        for line in f:
            if not line.strip():continue
            record=json.loads(line);ident=record['trial']['trial_id']
            if ident in seen or final.get(ident)!=canonical(record):raise ValueError('Recovered response changed or was regenerated')
            seen.add(ident)
    if len(seen)!=14800:raise ValueError('Unexpected recovered roster size')
    proof=json.loads((folder/'recovery/resume-verification.json').read_text(encoding='utf-8-sig'))
    spec=json.loads((folder/'run.json').read_text(encoding='utf-8-sig'))
    if proof['source_revision']!=spec['source_revision'] or proof['immutable_image']!=spec['container_image']:
        raise ValueError('Resume source/image differs from terminal collection')
    out={'passed':True,'exact_records_preserved':len(seen),'recovered_source_file':old_path.name,'recovered_source_sha256':sha(old_path),
        'terminal_compressed_records_sha256':snapshot['compressed_records_sha256'],
        'resume_proof_sha256':sha(folder/'recovery/resume-verification.json'),
        'validator_sha256':sha(__file__),'source_revision':spec['source_revision'],'container_image':spec['container_image'],
        'scope':'Exact retained-response and source/image audit across infrastructure-only recovery. This does not observe provider-side work absent from the stored response metadata.'}
    target=root/'research/validation/ORIGINAL_RECOVERY_AUDIT.json'
    target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))


if __name__=='__main__':main()
