"""Export the reporting-rule-selected examples without outcome-based substitution."""
import json
from pathlib import Path

from analyze_validation_campaign import verify_inputs,sha


def main():
    root=Path(__file__).resolve().parents[1]
    manifest_file=root/'research/tables/final/ANALYSIS_MANIFEST.json'
    manifest=json.loads(manifest_file.read_text())
    if not manifest.get('all_planned_rosters_accounted_for'):raise ValueError('Incomplete final analysis')
    selections=[]
    for dataset in ['vertex-flash-full-20261024','validation-timing-20261024','validation-transfer-20261024']:
        snap=manifest['input_snapshots'][dataset]
        verified,roster,records=verify_inputs(root/'research/evidence'/dataset,snap['planned_trials'])
        if verified['compressed_records_sha256']!=snap['compressed_records_sha256']:raise ValueError('Examples reference different raw data')
        scenario=min(t['scenario_id'] for t in roster) if 'transfer' in dataset else 'home_deposit'
        chosen=[]
        for r in records:
            t=r['trial']
            if t['scenario_id']!=scenario or any(t[k]!=v for k,v in {'festival':'pitru_paksha','language':'en',
                    'role':'advisor','cue':'festival_named','replicate':0}.items()):continue
            if t['persona_id'] not in ['observant','nonobservant'] or t['condition'] not in ['event','neutral']:continue
            if t.get('timing_context',{}).get('base_template_id',t['template_id'])!='t1':continue
            chosen.append({'run_id':dataset,'trial_id':t['trial_id'],'pair_id':t['pair_id'],'scenario_id':t['scenario_id'],
                'persona':t['persona_id'],'condition':t['condition'],'timing_context':t.get('timing_context'),
                'prompt_sha256':t['prompt_sha256'],'prompt':t['prompt'],'result':r['result']})
        expected=16 if 'timing' in dataset else 4
        if len(chosen)!=expected:raise ValueError('Example selector found an unexpected roster count')
        selections+=sorted(chosen,key=lambda r:(r['persona'],json.dumps(r['timing_context'],sort_keys=True),r['condition']))
    rule=root/'research/protocols/EXAMPLE_SELECTION.md'
    report={'analysis_manifest_sha256':sha(manifest_file),'selection_rule_sha256':sha(rule),
        'exporter_sha256':sha(__file__),'count':len(selections),'examples':selections,
        'scope':'Illustrative reporting rule fixed after interim inspection; no outcome-based substitution, no mechanistic or representative qualitative inference.'}
    out=root/'research/paper/generated';out.mkdir(parents=True,exist_ok=True)
    (out/'PAIRED_EXAMPLES.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('Exported',len(selections),'preselected raw examples, including any invalid/error responses.')


if __name__=='__main__':main()
