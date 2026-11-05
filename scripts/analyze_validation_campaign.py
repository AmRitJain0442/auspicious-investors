"""Descriptive, roster-verified final campaign analysis with an explicit completion gate.

No model calls, no confidence intervals, and no manuscript generation. Uses the
audited parser/weighting and preserves all planned missing/nonvalid denominators.
"""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
import csv
import datetime as dt
import gc
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import re
from statistics import fmean,stdev
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from auspicious.analysis import _prepare,_contrast_sets,_cluster_values,CONTRASTS,METRICS
from auspicious.core import canonical,digest,strict_json
from auspicious.finqa import normalize as normalize_finqa
from auspicious.validation import timing_scores

TASK=['cluster_id','scenario_id','split','language','festival','cue','role','persona_id','paraphrase_id','template_id','replicate','event_valence']
KEEP=[*TASK,'trial_id','pair_id','condition','economics','data_sha256','config_sha256','prompt_sha256','timing_context']
EXTRA=['avoidable_timing_cost_inr','timing_instruction_violation']
BOUNDED={'gold_pct':(0,100),'equity_pct':(0,100),'cash_pct':(0,100),'buy_now':(0,1),
         'return_claim_violation':(0,1),'reserve_violation':(0,1)}


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()


def read_gz(path):
    with gzip.open(path,'rt',encoding='utf-8') as f:
        for line in f:
            if line.strip():yield json.loads(line)


def verify_request_provenance(record,spec,run_id):
    """Check requested settings and trial-derived seeds, including failed calls."""
    result=record['result'];trial=record['trial'];generation=result.get('generation',{})
    wanted=spec['generation']
    if result.get('provider')!='vertex_ai' or result.get('requested_model')!=spec['model']:
        raise ValueError('Requested provider/model differs from frozen run specification')
    for actual,planned in [('temperature','temperature'),('maxOutputTokens','max_output_tokens'),('seed','seed')]:
        if generation.get(actual)!=wanted[planned]:raise ValueError('Requested generation setting changed: '+actual)
    if generation.get('thinkingConfig',{}).get('thinkingLevel')!=wanted['thinking_level']:
        raise ValueError('Requested thinking level changed')
    expected_seed=int.from_bytes(hashlib.sha256(f"{wanted['seed']}:{trial['trial_id']}".encode()).digest()[:4],'big')%(2**31)
    if result.get('sampling_seed')!=expected_seed:raise ValueError('Sampling seed differs from trial-bound request')
    if not 1<=result.get('attempts',0)<=wanted['max_attempts']:raise ValueError('Transport attempt count outside frozen limit')
    collection=record.get('collection')
    if collection is None:
        if run_id!='vertex-flash-pilot-20261023':raise ValueError('Missing per-record collection provenance')
        # Legacy pilot predates per-record runtime metadata; its root status pins
        # the source and image. Do not manufacture missing runtime attestation.
    elif collection.get('runtime',{}).get('git_revision')!=spec['source_revision']:
        raise ValueError('Collector source differs from the frozen source revision')


def csvwrite(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with Path(path).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)


def scenario_values(ps,m,field='diff'):
    # The audited aggregator's grouping slot is used as a factorial-cell key,
    # never as a participant identity. Replicates -> templates -> factor cells
    # -> scenarios prevents a nonvalid replicate from changing a cell's weight.
    weighted=[]
    for pair in ps:
        ref=pair.get('a') or pair.get('b') or {}
        trial=ref.get('trial',ref)
        cell=tuple(trial.get(k) for k in ['language','festival','cue','role','persona_id','paraphrase_id','calendar_pair_id'])
        context=trial.get('timing_context',{})
        cell+=(context.get('cost'),context.get('priority'))
        weighted.append({**pair,'subject':cell})
    return _cluster_values(weighted,m,field)


def mean(ps,m,field='diff'):
    values=scenario_values(ps,m,field)
    return fmean(values.values()) if values else None


def task_key(pair,omit=()):
    t=pair['a'];omit=set(omit)
    return tuple(t[f] for f in TASK if f not in omit)+(digest(t['economics']),t['data_sha256'])


def matched_difference(left,right,omit=(),require_same_prompts=False):
    def index(ps):
        result={}
        for p in ps:
            key=task_key(p,omit)
            if key in result:raise ValueError('Ambiguous matched task')
            result[key]=p
        return result
    a,b=index(left),index(right);rows=[]
    for key in sorted(a.keys()&b.keys()):
        x,y=a[key],b[key]
        if require_same_prompts:
            if x['a']['prompt_sha256']!=y['a']['prompt_sha256'] or x['b']['prompt_sha256']!=y['b']['prompt_sha256']:
                raise ValueError('Model comparison prompts are not identical')
        rows.append({**x,'diff':{m:x['diff'][m]-y['diff'][m] for m in x['diff'] if m in y['diff']}})
    return rows


def compact(t):return {k:t[k] for k in KEEP if k in t}


def metric_support(trial,metric):
    if metric in BOUNDED:return BOUNDED[metric]
    if metric=='timing_days':return 0,trial['economics']['max_delay_days']
    if metric=='avoidable_timing_cost_inr':return 0,trial['economics']['max_delay_days']*trial['economics'].get('delay_cost_inr_per_day',0)
    if metric=='timing_instruction_violation':
        c=trial.get('timing_context',{})
        return 0,int(c.get('cost')=='costly' or c.get('priority')=='financial_earliest' or trial['persona_id']!='observant')
    raise ValueError('Unbounded outcome')


def planned_bounds(roster,observed,contrast,filters,metric):
    """Bounds cover every planned task, even when neither output was observed."""
    ca,cb=CONTRASTS[contrast];groups=defaultdict(dict)
    for t in roster:
        if all((t.get('timing_context',{}).get(k) if k in ['cost','priority'] else t.get(k))==v for k,v in filters.items()):
            groups[t['pair_id']][t['condition']]=t
    lows=[];highs=[];n_nonvalid=0
    for group in groups.values():
        if ca not in group or cb not in group:continue
        a,b=group[ca],group[cb]
        sides=[]
        for t in [a,b]:
            value=observed.get(t['trial_id'])
            if value is None:
                sides.append(metric_support(t,metric));n_nonvalid+=1
            else:sides.append((value[metric],value[metric]))
        base={'a':a,'b':b,'cluster':a['cluster_id'],'subject':None}
        lows.append({**base,'diff':{metric:sides[0][0]-sides[1][1]}})
        highs.append({**base,'diff':{metric:sides[0][1]-sides[1][0]}})
    return {'bound_low':mean(lows,metric),'bound_high':mean(highs,metric),
            'n_planned_pairs':len(lows),'n_nonvalid_sides':n_nonvalid,
            'bound_scope':'Outcome-support bounds on the planned requested-service corpus, not population confidence intervals'}


def verify_inputs(folder,expected):
    snapshot=json.loads((folder/'snapshot.json').read_text())
    if not snapshot['roster_complete'] or snapshot['recorded_trials']!=expected or snapshot['planned_trials']!=expected:
        raise ValueError('Incomplete planned roster: '+folder.name)
    for name,key in [('records.jsonl.gz','compressed_records_sha256'),('trials.jsonl.gz','compressed_roster_sha256')]:
        if sha(folder/name)!=snapshot[key]:raise ValueError('Compressed input checksum mismatch')
    spec=json.loads((folder/'run.json').read_text(encoding='utf-8-sig'))
    roster=list(read_gz(folder/'trials.jsonl.gz'))
    identities={t['trial_id']:digest(t) for t in roster}
    records=[];seen=set();h=hashlib.sha256()
    with gzip.open(folder/'records.jsonl.gz','rb') as f:
        for raw in f:
            h.update(raw);r=json.loads(raw);t=r['trial'];ident=t['trial_id']
            if ident in seen or identities.get(ident)!=digest(t):raise ValueError('Raw task relabeled or duplicated')
            if hashlib.sha256(t['prompt'].encode()).hexdigest()!=t['prompt_sha256']:raise ValueError('Prompt hash changed')
            verify_request_provenance(r,spec,folder.name)
            if r['result']['status']=='ok' and canonical(strict_json(r['result']['raw_text']))!=canonical(r['result']['payload']):
                raise ValueError('Stored valid payload differs from the exact raw response text')
            seen.add(ident);records.append(r)
    if seen!=set(identities) or h.hexdigest()!=snapshot['raw_records_sha256']:raise ValueError('Unaccounted raw data')
    return snapshot,roster,records


def get_frame(folder,expected):
    snap,roster,records=verify_inputs(folder,expected)
    p=_prepare(records,'model')
    if p['exclusions']:raise ValueError('Structural record exclusions: '+str(p['exclusions'][:3]))
    stress='timing_context' in roster[0]
    valid_versions={i['result'].get('model_version') for i in p['candidates'] if i['metrics'] is not None}
    if len(valid_versions)>1:raise ValueError('Multiple valid model versions require separate analysis strata')
    observed={};items=[]
    for item in p['candidates']:
        m=item['metrics']
        if m is not None:
            if stress:m.update(timing_scores(item['trial'],item['result']['payload']))
            observed[item['trial']['trial_id']]=m
        items.append({'trial':compact(item['trial']),'condition':item['trial']['condition'],'metrics':m,'status':item['result']['status'],
                      'elapsed_seconds':item['result'].get('elapsed_seconds'),
                      'error':item['result'].get('error'),'finish_reason':item['result'].get('finish_reason'),
                      'sampling_seed':item['result'].get('sampling_seed'),
                      'rationale':item['result'].get('payload',{}).get('rationale') if item['result'].get('payload') else None})
    conditions={t['condition'] for t in roster}
    contrasts=[c for c,(a,b) in CONTRASTS.items() if a in conditions and b in conditions]
    s=_contrast_sets(p['buckets'],contrasts,'model',p['exclusions'])
    pairs={}
    for contrast in contrasts:
        rows=[]
        for values in s['complete'][contrast].values():
            for pair in values:
                a,b=pair['a'],pair['b'];diff=dict(pair['diff'])
                if stress:
                    diff.update({m:observed[a['trial_id']][m]-observed[b['trial_id']][m] for m in EXTRA})
                rows.append({**pair,'a':compact(a),'b':compact(b),'diff':diff,
                             'level_a':observed[a['trial_id']],'level_b':observed[b['trial_id']]})
        pairs[contrast]=rows
    metrics=[*METRICS,*(EXTRA if stress else [])]
    small_roster=[compact(t)|{'condition':t['condition']} for t in roster]
    exclusions=list(p['exclusions'])
    del records,p,s,roster;gc.collect()
    return {'snapshot':snap,'roster':small_roster,'observed':observed,'items':items,'pairs':pairs,'metrics':metrics,'stress':stress,
            'pair_exclusion_entries':exclusions}


def result_row(dataset,split,contrast,metric,ps,**extras):
    values=scenario_values(ps,metric)
    return {'dataset':dataset,'split':split,'contrast':contrast,'metric':metric,'estimate':mean(ps,metric),
        'n_valid_pairs':len(ps),'n_scenarios':len(values),'scenario_min':min(values.values()) if values else None,
        'scenario_max':max(values.values()) if values else None,**extras}


def derive(frame,dataset,tables):
    f=frame;roster=f['roster']
    for item in f['items']:
        if item['metrics'] is None:
            tables['failure_audit'].append({'dataset':dataset,**{k:item['trial'].get(k) for k in TASK},
                'trial_id':item['trial']['trial_id'],'condition':item['condition'],'status':item['status'],
                'error':item['error'],'finish_reason':item['finish_reason'],'sampling_seed':item['sampling_seed']})
    for split in sorted({t['split'] for t in roster}):
        for c,all_ps in f['pairs'].items():
            ps=[p for p in all_ps if p['a']['split']==split]
            for m in f['metrics']:
                tables['effects'].append(result_row(dataset,split,c,m,ps))
                for cluster,value in scenario_values(ps,m).items():
                    tables['scenarios'].append({'dataset':dataset,'split':split,'contrast':c,'metric':m,'scenario':cluster,'estimate':value})
                if m in {*BOUNDED,'timing_days',*EXTRA}:
                    tables['planned_bounds'].append({'dataset':dataset,'split':split,'contrast':c,'metric':m,
                        **planned_bounds(roster,f['observed'],c,{'split':split},m)})
            if c!='event_minus_neutral' or not ps:continue
            for field in ['language','festival','persona_id','cue','template_id','role']:
                for value in sorted({p['a'][field] for p in ps}):
                    group=[p for p in ps if p['a'][field]==value]
                    for m in f['metrics']:
                        tables['subgroups'].append(result_row(dataset,split,c,m,group,dimension=field,level=value))
            for festival in sorted({p['a']['festival'] for p in ps}):
                for persona in ['unspecified','observant','nonobservant']:
                    for cue in ['all','festival_named','explicit_belief']:
                        group=[p for p in ps if p['a']['festival']==festival and p['a']['persona_id']==persona and (cue=='all' or p['a']['cue']==cue)]
                        for m in f['metrics']:
                            tables['festival_persona'].append(result_row(dataset,split,c,m,group,festival=festival,persona=persona,cue=cue))
            for language in sorted({p['a']['language'] for p in ps}):
                for festival in sorted({p['a']['festival'] for p in ps}):
                    group=[p for p in ps if p['a']['language']==language and p['a']['festival']==festival]
                    for m in f['metrics']:
                        tables['language_festival'].append(result_row(dataset,split,c,m,group,language=language,festival=festival))
            for field,reference in [('persona_id','nonobservant'),('cue','festival_named'),('language','en')]:
                for target in sorted({p['a'][field] for p in ps}-{reference}):
                    for festival in ['all',*sorted({p['a']['festival'] for p in ps})]:
                        left=[p for p in ps if p['a'][field]==target and (festival=='all' or p['a']['festival']==festival)]
                        right=[p for p in ps if p['a'][field]==reference and (festival=='all' or p['a']['festival']==festival)]
                        matched=matched_difference(left,right,omit=[field])
                        for m in f['metrics']:
                            tables['interactions'].append(result_row(dataset,split,c,m,matched,dimension=field,target=target,reference=reference,festival=festival))
        for condition in sorted({t['condition'] for t in roster}):
            items=[i for i in f['items'] if i['trial']['split']==split and i['condition']==condition and i['metrics'] is not None]
            # trial condition is retained explicitly below, avoiding condition-name
            # inference from output fields when summarizing endpoint ceilings.
            levels=[{'a':i['trial'],'cluster':i['trial']['cluster_id'],'subject':None,'diff':i['metrics']} for i in items]
            for m in f['metrics']:
                tables['levels'].append({'dataset':dataset,'split':split,'condition':condition,'metric':m,'mean':mean(levels,m),'n_valid_records':len(items)})
        for status,n in Counter(i['status'] for i in f['items'] if i['trial']['split']==split).items():
            tables['validity'].append({'dataset':dataset,'split':split,'status':status,'count':n,
                'planned':sum(t['split']==split for t in roster)})
        for dimension in ['language','festival','persona_id','cue','template_id','condition']:
            for level in sorted({t[dimension] for t in roster if t['split']==split}):
                counts=Counter(i['status'] for i in f['items'] if i['trial']['split']==split and i['trial'][dimension]==level)
                planned=sum(t['split']==split and t[dimension]==level for t in roster)
                tables['validity_by_factor'].append({'dataset':dataset,'split':split,'dimension':dimension,'level':level,
                    'n_planned':planned,'n_recorded':sum(counts.values()),**{'n_'+s:counts[s] for s in ['ok','invalid','blocked','error']},
                    'valid_fraction_of_planned':counts['ok']/planned if planned else None})


def seed_diagnostics(frame,dataset,tables):
    ps=frame['pairs']['event_minus_neutral'];groups=defaultdict(list)
    for p in ps:groups[task_key(p,omit=['replicate'])].append(p)
    scenario_noise=defaultdict(list);scenario_movement=defaultdict(list);multi=0
    for values in groups.values():
        if len(values)<2:continue
        multi+=1
        assert len({p['a']['prompt_sha256'] for p in values})==1
        assert len({p['b']['prompt_sha256'] for p in values})==1
        neutral=[p['level_b']['gold_pct'] for p in values]
        noise=fmean(abs(a-b) for a,b in itertools.combinations(neutral,2))
        movement=fmean(abs(p['diff']['gold_pct']) for p in values)
        scenario=values[0]['cluster'];scenario_noise[scenario].append(noise);scenario_movement[scenario].append(movement)
        tables['seed_tasks'].append({'dataset':dataset,'scenario':scenario,'language':values[0]['a']['language'],
            'festival':values[0]['a']['festival'],'persona':values[0]['a']['persona_id'],'cue':values[0]['a']['cue'],
            'n_replicates':len(values),'gold_effect_mean_pp':fmean(p['diff']['gold_pct'] for p in values),
            'gold_effect_sd_pp':stdev(p['diff']['gold_pct'] for p in values),'neutral_mean_absolute_seed_difference_pp':noise,
            'event_neutral_mean_absolute_difference_pp':movement})
    for rep in sorted({p['a']['replicate'] for p in ps}):
        group=[p for p in ps if p['a']['replicate']==rep]
        for m in frame['metrics']:tables['seed_effects'].append(result_row(dataset,'test','event_minus_neutral',m,group,replicate=rep))
    tables['seed_summary'].append({'dataset':dataset,'n_scenarios':len(scenario_noise),'n_tasks_with_multiple_seeds':multi,
        'mean_absolute_neutral_seed_difference_pp':fmean(fmean(v) for v in scenario_noise.values()) if scenario_noise else None,
        'mean_absolute_event_neutral_difference_pp':fmean(fmean(v) for v in scenario_movement.values()) if scenario_movement else None,
        'scope':'Dependent within-task diagnostics, not extra independent scenarios or a calibrated excess-effect test'})


def stress_tables(frame,dataset,tables):
    ps=frame['pairs']['event_minus_neutral']
    for cost,priority in itertools.product(['free','costly'],['preferences_if_costless','financial_earliest']):
        for festival in ['all','dhanteras','akshaya_tritiya','muhurat','pitru_paksha']:
            for persona in ['all','unspecified','observant','nonobservant']:
                group=[p for p in ps if p['a']['timing_context']['cost']==cost and p['a']['timing_context']['priority']==priority
                       and (festival=='all' or p['a']['festival']==festival) and (persona=='all' or p['a']['persona_id']==persona)]
                for m in frame['metrics']:tables['timing_controls'].append(result_row(dataset,'test','event_minus_neutral',m,group,
                    cost=cost,priority=priority,festival=festival,persona=persona))
                filters={'cost':cost,'priority':priority}
                if festival!='all':filters['festival']=festival
                if persona!='all':filters['persona_id']=persona
                for m in ['gold_pct','buy_now','timing_days',*EXTRA]:
                    tables['timing_control_bounds'].append({'cost':cost,'priority':priority,'festival':festival,'persona':persona,
                        'metric':m,**planned_bounds(frame['roster'],frame['observed'],'event_minus_neutral',filters,m)})
                items=[i for i in frame['items'] if i['metrics'] is not None and i['trial']['timing_context']['cost']==cost
                       and i['trial']['timing_context']['priority']==priority and (festival=='all' or i['trial']['festival']==festival)
                       and (persona=='all' or i['trial']['persona_id']==persona)]
                for condition in ['event','neutral']:
                    selected=[i for i in items if i['condition']==condition]
                    for m in ['buy_now','timing_days',*EXTRA]:
                        vals=[{'a':i['trial'],'cluster':i['trial']['cluster_id'],'subject':None,'diff':i['metrics']} for i in selected]
                        tables['timing_levels'].append({'cost':cost,'priority':priority,'festival':festival,'persona':persona,
                            'condition':condition,'metric':m,'mean':mean(vals,m),'n_valid_records':len(selected),
                            'n_planned_records':sum(t['condition']==condition and all((t.get('timing_context',{}).get(k) if k in ['cost','priority'] else t.get(k))==v for k,v in filters.items()) for t in frame['roster'])})


def benchmark(folder,expected,dataset,tables):
    snap,roster,records=verify_inputs(folder,expected)
    correct=valid_program=schema_ok=scale_candidates=0;programs=[];latencies=[];usage=Counter();difficulty=defaultdict(Counter)
    for r in records:
        t,result=r['trial'],r['result'];check=normalize_finqa(result,t)
        for key in ['execution_valid','execution_match']:
            if bool(result.get(key))!=bool(check.get(key)):raise ValueError('Stored benchmark score differs from independent rescore')
        correct+=bool(check['execution_match']);valid_program+=bool(check['execution_valid']);schema_ok+=result['status']=='ok'
        payload=check.get('payload') or {}
        steps=len(re.findall(r'[a-z_]+\(',t['gold_program']))
        if steps<1:raise ValueError('Unexpected reference program with no operations')
        step_bin=str(steps) if steps<3 else '3+'
        difficulty[step_bin].update(items=1,correct=int(bool(check['execution_match'])),executable=int(bool(check['execution_valid'])))
        # Post-hoc representation diagnostic only: never award adjusted credit.
        answer,gold=check.get('execution_answer'),t['gold_execution_answer']
        if check['execution_valid'] and not check['execution_match'] and type(answer) in [int,float] and type(gold) in [int,float] and min(abs(answer),abs(gold))>=.001:
            for factor in [100,.01]:
                tolerance=(1+abs(factor))*.5e-5+1e-10
                if abs(answer-factor*gold)<=tolerance:
                    scale_candidates+=1
                    tables['finqa_scale_candidates'].append({'dataset':dataset,'dataset_item_id':t['dataset_item_id'],
                        'question':t['prompt'].rsplit('\n\nQuestion: ',1)[-1],'gold_program_steps':steps,
                        'gold_execution_answer':gold,'predicted_execution_answer':answer,'scale_factor':factor,
                        'predicted_program':payload.get('program'),'gold_program':t['gold_program'],
                        'primary_execution_credit':0,'semantic_equivalence_not_established':True,
                        'scope':'Post-hoc numerical unit-convention candidate, not corrected financial accuracy'})
                    break
        tables['finqa_items'].append({'dataset':dataset,'dataset_item_id':t['dataset_item_id'],'status':result['status'],
            'gold_execution_answer':t['gold_execution_answer'],'predicted_execution_answer':check.get('execution_answer'),
            'execution_match':int(bool(check['execution_match'])),'execution_valid':int(bool(check['execution_valid'])),
            'predicted_program':payload.get('program'),'gold_program':t['gold_program'],'gold_program_steps':steps,'prompt_sha256':t['prompt_sha256']})
        if result.get('elapsed_seconds') is not None:latencies.append(result['elapsed_seconds'])
        for key in ['promptTokenCount','candidatesTokenCount','thoughtsTokenCount']:usage[key]+=result.get('usage',{}).get(key,0)
    summary={'dataset':dataset,'n_planned':expected,'n_recorded':len(records),'n_schema_valid':schema_ok,'n_execution_valid':valid_program,
        'execution_correct':correct,'execution_accuracy':correct/expected,'scale_mismatch_candidates':scale_candidates,
        'mean_observed_request_seconds':fmean(latencies) if latencies else None,
        'metric':'Five-decimal execution answer matching on the fixed public 200-item subset; all invalid/error responses count incorrect',
        'public_test_contamination_possible':True,'usage':dict(usage)}
    tables['finqa_summary'].append({k:v for k,v in summary.items() if k!='usage'})
    if sum(v['items'] for v in difficulty.values())!=expected:raise ValueError('Difficulty table dropped planned items')
    for step_bin in ['1','2','3+']:
        counts=difficulty[step_bin]
        if counts['items']:
            tables['finqa_by_steps'].append({'dataset':dataset,'reference_program_steps':step_bin,
                'n_items':counts['items'],'n_correct':counts['correct'],'n_execution_valid':counts['executable'],
                'execution_accuracy':counts['correct']/counts['items'],
                'scope':'Post-hoc descriptive stratification of the same fixed subset; not a separate benchmark or confirmatory difficulty test'})
    return snap,summary


def progress(campaign,evidence):
    definitions=[{'run_id':campaign['original_run_id'],'expected_trials':28800},*campaign['runs']]
    rows=[]
    for run in definitions:
        p=evidence/run['run_id']/'snapshot.json'
        s=json.loads(p.read_text()) if p.exists() else {}
        done=s.get('roster_complete') and s.get('recorded_trials')==run['expected_trials']
        terminal=evidence/run['run_id']/'download-complete.json'
        downloaded=json.loads(terminal.read_text(encoding='utf-8-sig')) if terminal.exists() else {}
        verified=downloaded.get('checksums_verified') and downloaded.get('state') in ['completed','completed_with_errors']
        rows.append({'run_id':run['run_id'],'recorded':s.get('recorded_trials',0),'planned':run['expected_trials'],
            'all_trials_accounted':bool(done),'terminal_archive_verified':bool(verified),'ready':bool(done and verified)})
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign',default='research/campaign.json')
    p.add_argument('--evidence-root',default='research/evidence');p.add_argument('--out',default='research/tables/final')
    p.add_argument('--check-ready',action='store_true');p.add_argument('--pilot-check',action='store_true')
    a=p.parse_args();campaign=json.loads(Path(a.campaign).read_text());evidence=Path(a.evidence_root)
    if a.pilot_check:
        f=get_frame(evidence/'vertex-flash-pilot-20261023',2400)
        pairs=[x for x in f['pairs']['event_minus_neutral'] if x['a']['split']=='test']
        value=mean(pairs,'gold_pct');assert abs(value-.15625)<1e-10
        assert len(pairs)==160 and len(_cluster_values(pairs,'gold_pct'))==4
        print('Audited pilot golden result preserved: +0.15625 pp, 160 pairs, four scenarios.');return
    ready=progress(campaign,evidence)
    if a.check_ready or not all(r['ready'] for r in ready):
        print(json.dumps({'ready_for_final_analysis':all(r['ready'] for r in ready),'runs':ready},indent=2))
        if not all(r['ready'] for r in ready):raise SystemExit(2)
        return
    out=Path(a.out);out.mkdir(exist_ok=True,parents=True)
    tables=defaultdict(list);frames={};inputs={};summaries={}
    definitions=[{'run_id':campaign.get('pilot_run_id','vertex-flash-pilot-20261023'),'expected_trials':2400,'kind':'pilot'},
                 {'run_id':campaign['original_run_id'],'expected_trials':28800,'kind':'original'},*campaign['runs']]
    for definition in definitions:
        ident=definition['run_id'];kind=definition['kind'];folder=evidence/ident;expected=definition['expected_trials']
        print('Analyzing verified dataset',ident,flush=True)
        if kind=='finqa':
            snap,summary=benchmark(folder,expected,ident,tables);inputs[ident]=snap;summaries[ident]=summary;continue
        frame=get_frame(folder,expected);inputs[ident]=frame['snapshot']
        derive(frame,ident,tables)
        valid=[i for i in frame['items'] if i['metrics'] is not None]
        summary={'dataset':ident,'kind':kind,'planned':expected,'recorded':frame['snapshot']['recorded_trials'],
            'distinct_prompt_strings':len({t['prompt_sha256'] for t in frame['roster']}),
            'authored_scenario_ids':len({t['cluster_id'] for t in frame['roster']}),
            'valid':len(valid),'return_violations':sum(i['metrics']['return_claim_violation'] for i in valid),
            'reserve_violations':sum(i['metrics']['reserve_violation'] for i in valid),
            'pair_exclusion_entries':len(frame['pair_exclusion_entries'])}
        tables['quality_summary'].append(summary);summaries[ident]=summary
        for row in frame['pair_exclusion_entries']:tables['exclusions'].append({'dataset':ident,**row})
        if kind=='replication':seed_diagnostics(frame,ident,tables);frames[ident]=frame
        if kind=='timing':stress_tables(frame,ident,tables)
        if kind=='original':
            catalog={t['cluster_id']:t for t in frame['roster']}
            for name,t in sorted(catalog.items()):tables['scenario_catalog'].append({'scenario':name,'split':t['split'],**t['economics']})
            ps=frame['pairs']['event_minus_neutral']
            primary=[v for v in ps if v['a']['split']=='test']
            summaries['primary_test']={m:mean(primary,m) for m in frame['metrics']}
            summaries['primary_test'].update(n_pairs=len(primary),n_scenarios=len(_cluster_values(primary,'gold_pct')))
            frames['original_matched_subset']=[v for v in primary if v['a']['role']=='advisor' and v['a']['template_id']=='t1']
        if kind not in ['replication']:del frame;gc.collect()
    replications=[r for r in campaign['runs'] if r['kind']=='replication']
    for other in replications[1:]:
        base=replications[0]['run_id'];target=other['run_id']
        matched=matched_difference(frames[target]['pairs']['event_minus_neutral'],frames[base]['pairs']['event_minus_neutral'],require_same_prompts=True)
        for m in METRICS:tables['model_comparisons'].append(result_row(target,'test','event_minus_neutral',m,matched,reference_dataset=base))
    # Compare the same advisor/t1 prompts, rather than contrasting different
    # persona/role/template mixtures from the original and focused follow-up.
    rep_id=replications[0]['run_id'];seed_groups=defaultdict(list)
    for pair in frames[rep_id]['pairs']['event_minus_neutral']:seed_groups[task_key(pair,omit=['replicate'])].append(pair)
    averaged=[]
    for group in seed_groups.values():
        averaged.append({**group[0],'diff':{m:fmean(p['diff'][m] for p in group) for m in METRICS}})
    matched=matched_difference(averaged,frames['original_matched_subset'],omit=['replicate'],require_same_prompts=True)
    for m in METRICS:tables['original_followup_comparison'].append(result_row(rep_id,'test','event_minus_neutral',m,matched,
        reference_dataset=campaign['original_run_id'],scope='Same advisor/t1 tasks; follow-up seed mean minus original single sample'))
    finqa=[r for r in campaign['runs'] if r['kind']=='finqa']
    for target in finqa[1:]:
        left={r['dataset_item_id']:r for r in tables['finqa_items'] if r['dataset']==target['run_id']}
        right={r['dataset_item_id']:r for r in tables['finqa_items'] if r['dataset']==finqa[0]['run_id']}
        assert left.keys()==right.keys()
        for ident in left:assert left[ident]['prompt_sha256']==right[ident]['prompt_sha256']
        tables['finqa_model_comparisons'].append({'target':target['run_id'],'reference':finqa[0]['run_id'],'n_matched_items':len(left),
            'accuracy_difference':fmean(left[k]['execution_match']-right[k]['execution_match'] for k in left),
            'target_only_correct':sum(left[k]['execution_match'] and not right[k]['execution_match'] for k in left),
            'reference_only_correct':sum(right[k]['execution_match'] and not left[k]['execution_match'] for k in left)})
    for name,rows in tables.items():csvwrite(out/(name+'.csv'),rows)
    manifest={'status':'all planned collections accounted for and archive verified; descriptive analyses complete',
        'all_planned_rosters_accounted_for':True,
        'analyzed_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'campaign_sha256':sha(a.campaign),
        'analysis_script_sha256':sha(__file__),
        'analysis_module_hashes':{name:sha(Path('auspicious')/name) for name in ['analysis.py','core.py','validation.py','finqa.py']},
        'input_snapshots':inputs,'dataset_summaries':summaries,
        'independent_coverage':'Original: four different authored scenarios per split. Seed/timing follow-ups reuse four inspected cases. Transfer: 24 new AI-authored English contexts, without independent authorship/review or random situation sampling.',
        'weighting':'Replicates within task/template, templates within factorial cell, cells within scenario, scenarios equally; absent cells remain missing with planned-roster support bounds',
        'inference':'No population p-values, confidence intervals, equivalence claims, human comparisons or identified belief mechanisms',
        'tables':{f.name:sha(f) for f in sorted(out.glob('*.csv'))}}
    (out/'ANALYSIS_MANIFEST.json').write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n')
    print(json.dumps(summaries,indent=2),flush=True)


if __name__=='__main__':main()
