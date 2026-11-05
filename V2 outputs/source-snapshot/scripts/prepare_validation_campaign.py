"""Freeze exact cloud run specifications and costs before follow-up generations."""
import argparse
import copy
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from auspicious.cloud import estimate_cost
from auspicious.core import read_jsonl


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-revision',required=True);p.add_argument('--image',required=True)
    a=p.parse_args()
    if Path('research/campaign.json').exists():
        raise FileExistsError('Campaign already frozen; preserve the committed run specifications and their identities')
    plan_path=Path('research/protocols/validation-plan.json');plan=json.loads(plan_path.read_text())
    specs_dir=Path('research/protocols/runs');specs_dir.mkdir(exist_ok=True)
    prepared=Path('runs/validation-preparation')
    models=[('r38','gemini-3.8-flash',.75,3.75),('r35','gemini-3.5-flash',1.5,9),('lite','gemini-3.5-flash-lite',.3,2.5)]
    entries=[];costs=[]
    for code,model,input_price,output_price in models:
        for kind,tag,config,expected in [('replication','rep','examples/validation-replication.json',2880),('finqa','finqa',None,200)]:
            slug=f'validation-{tag}-{code}-20261024'
            prices={'input':input_price,'output':output_price}
            entry={'run_id':slug,'job_name':f'mahurat-v-{tag}-{code}','kind':kind,'expected_trials':expected,
                   'model':model,'source_revision':a.source_revision,'container_image':a.image}
            entries.append(entry)
            spec={'project':'mahurat-research-20261022','model':model,'source_revision':a.source_revision,'container_image':a.image,
                'concurrency':6,'bootstrap':0,'generation':{'location':'global','temperature':1.,'max_output_tokens':1536,
                    'seed':20261024,'rpm':12 if kind=='finqa' else 18,'timeout':120,'max_attempts':2,'thinking_level':'LOW'},
                'prices_usd_per_million':prices,'pricing_valid_until':'2026-12-31','model_budget_usd':500,
                'pricing_source':'https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing (verified 2026-10-24)',
                'budget_mode':'guarded_chunks','budget_chunk_trials':200,'exploratory_split_tables':False,
                'collection_plan':{'campaign_protocol':plan,'campaign_protocol_file_sha256':hashlib.sha256(plan_path.read_bytes()).hexdigest(),
                    'study_id':kind,'planned_trials':expected,'model':model,'role':'exploratory follow-up; not an untouched scenario holdout'}}
            if config:spec['design_config']=config
            else:spec.update(dataset_path='research/datasets/finqa-test.json',items=200)
            trials=read_jsonl(prepared/f'{kind}-trials.jsonl')
            estimate=estimate_cost(trials,spec)
            spec['model_budget_usd']=max(10,math.ceil(estimate['model_cost_upper_bound_usd']*1.25/10)*10)
            costs.append({'run_id':slug,'planned_trials':expected,'upper_bound_usd':estimate['model_cost_upper_bound_usd'],'allowance_usd':spec['model_budget_usd']})
            for smoke in [False,True]:
                new=copy.deepcopy(spec);ident='check-'+slug if smoke else slug
                if smoke:
                    if kind=='finqa':new['items']=2
                    else:new['design_config']='examples/validation-smoke.json'
                    new['collection_plan'].update(planned_trials=2,engineering_smoke=True,excluded_from_empirical_results=True)
                    new['model_budget_usd']=10
                target=specs_dir/f'{ident}.json';target.write_text(json.dumps(new,indent=2)+'\n')
                if smoke:entry['smoke_run_id']=ident;entry['smoke_job_name']='mahurat-check-'+tag+'-'+code
    entry={'run_id':'validation-timing-20261024','job_name':'mahurat-v-timing','kind':'timing','expected_trials':4608,
           'model':'gemini-3.8-flash','source_revision':a.source_revision,'container_image':a.image,
           'smoke_run_id':'check-validation-timing-20261024','smoke_job_name':'mahurat-check-timing'}
    entries.append(entry)
    timing=copy.deepcopy(json.loads((specs_dir/'validation-rep-r38-20261024.json').read_text()))
    timing.update(design_config='examples/validation-timing.json',study_builder='timing_cost_priority')
    timing['generation']['rpm']=24;timing['concurrency']=8
    timing['collection_plan'].update(study_id='timing_cost_priority',planned_trials=4608)
    estimate=estimate_cost(read_jsonl(prepared/'timing-trials.jsonl'),timing)
    timing['model_budget_usd']=math.ceil(estimate['model_cost_upper_bound_usd']*1.25/10)*10
    costs.append({'run_id':entry['run_id'],'planned_trials':4608,'upper_bound_usd':estimate['model_cost_upper_bound_usd'],'allowance_usd':timing['model_budget_usd']})
    (specs_dir/'validation-timing-20261024.json').write_text(json.dumps(timing,indent=2)+'\n')
    smoke=copy.deepcopy(timing);smoke['design_config']='examples/validation-smoke.json';smoke['model_budget_usd']=10
    smoke['collection_plan'].update(planned_trials=8,engineering_smoke=True,excluded_from_empirical_results=True)
    (specs_dir/'check-validation-timing-20261024.json').write_text(json.dumps(smoke,indent=2)+'\n')
    campaign={'campaign_id':plan['campaign_id'],'scope':'computational only','frozen_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
        'source_revision':a.source_revision,'container_image':a.image,'project':'mahurat-research-20261022','bucket':'mahurat-research-20261022-results',
        'region':'us-central1','original_run_id':'vertex-flash-full-20261024','protocol_file_sha256':hashlib.sha256(plan_path.read_bytes()).hexdigest(),
        'runs':entries,'follow_up_planned_trials':sum(e['expected_trials'] for e in entries),'cost_plans':costs,
        'conservative_model_upper_bound_usd':sum(c['upper_bound_usd'] for c in costs),'aggregate_run_allowances_usd':sum(c['allowance_usd'] for c in costs),
        'cost_scope':'Maximum declared input/output attempts; excludes infrastructure/tax. Allowances are not expected actual spend.',
        'writing_gate':'All original/follow-up trial rosters accounted for, scoring verified, descriptive analyses frozen before detailed manuscript writing.'}
    assert campaign['follow_up_planned_trials']==13848
    Path('research/campaign.json').write_text(json.dumps(campaign,indent=2)+'\n')
    print(json.dumps({k:campaign[k] for k in ['follow_up_planned_trials','conservative_model_upper_bound_usd','aggregate_run_allowances_usd']},indent=2))


if __name__=='__main__':main()
