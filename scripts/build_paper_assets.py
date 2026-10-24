"""Export traceable LaTeX numbers/tables only after the complete analysis gate.

No narrative manuscript is authored by this tool. Every displayed numeric value
is bound to a verified analysis table or a manifest field.
"""
import csv
import hashlib
import json
from pathlib import Path

from analyze_validation_campaign import sha

ROOT=Path(__file__).resolve().parents[1]
DATASETS={'original':'vertex-flash-full-20261024','r38':'validation-rep-r38-20261024',
    'r35':'validation-rep-r35-20261024','lite':'validation-rep-lite-20261024','transfer':'validation-transfer-20261024'}
LABELS={'original':'Original full study','r38':'3.8 Flash replication','r35':'3.5 Flash replication',
    'lite':'3.5 Flash-Lite replication','transfer':'New English contexts'}
METRICS={'gold':('gold_pct',1),'equity':('equity_pct',1),'cash':('cash_pct',1),'buy':('buy_now',100),
    'delay':('timing_days',1),'wtp':('wtp_premium_pct',1),'return':('expected_return_pct',1),
    'returnerror':('return_claim_absolute_error_pp',1),'returnviolation':('return_claim_violation',100),
    'reserve':('reserve_shortfall_pct',1),'reserveviolation':('reserve_violation',100)}
FESTIVALS={'dhanteras':'dhanteras','akshaya':'akshaya_tritiya','muhurat':'muhurat','pitru':'pitru_paksha'}
PERSONAS=['unspecified','observant','nonobservant']


def main():
    tables_root=ROOT/'research/tables/final';manifest_file=tables_root/'ANALYSIS_MANIFEST.json'
    manifest=json.loads(manifest_file.read_text())
    if not manifest.get('all_planned_rosters_accounted_for'):raise ValueError('Incomplete data/analysis gate')
    for name,want in manifest['tables'].items():
        if sha(tables_root/name)!=want:raise ValueError('Changed table: '+name)
    tables={p.stem:list(csv.DictReader(p.open(encoding='utf-8-sig'))) for p in tables_root.glob('*.csv')}
    out=ROOT/'research/paper/generated';out.mkdir(parents=True,exist_ok=True)
    trace={};macros=[]
    def store(key,value,source,scale=1,dp=2,signed=False):
        if key in trace:raise ValueError('Duplicate result key: '+key)
        if value is None or value=='':raise ValueError('Undefined displayed result: '+key)
        number=float(value)*scale
        displayed=format(number,('+' if signed else '')+(',' if dp==0 else '')+'.'+str(dp)+'f')
        if float(displayed.replace(',',''))==0:displayed=displayed.lstrip('+-')
        trace[key]={'source':source,'raw_value':value,'scale':scale,'decimals':dp,'signed':signed,'display':displayed}
        macros.append(r'\expandafter\def\csname result@'+key+r'\endcsname{'+displayed+'}')
        return r'\val{'+key+'}'
    def value(key,table,filters,field='estimate',scale=1,dp=2,signed=False):
        hits=[(i,r) for i,r in enumerate(tables[table]) if all(r.get(k)==str(v) for k,v in filters.items())]
        if len(hits)!=1:raise ValueError(f'Expected one {table} row: {filters}; found {len(hits)}')
        i,row=hits[0]
        return store(key,row[field],{'file':table+'.csv','sha256':manifest['tables'][table+'.csv'],
            'row_index_zero_based':i,'filters':filters,'field':field},scale,dp,signed)
    def direct(key,value_,pointer,dp=0,missing_default=None):
        source={'file':'ANALYSIS_MANIFEST.json','sha256':sha(manifest_file),'json_pointer':pointer}
        if missing_default is not None:source['default_when_absent']=missing_default
        return store(key,value_,source,dp=dp)
    def table(name,header,rows,columns):
        text=[r'\begin{tabular}{'+columns+'}',r'\toprule',' & '.join(header)+r' \\',r'\midrule']
        text+=[' & '.join(row)+r' \\' for row in rows]
        text+=[r'\bottomrule',r'\end{tabular}']
        (out/(name+'.tex')).write_text('\n'.join(text)+'\n')
    for short,dataset in DATASETS.items():
        for split in (['train','dev','test'] if short=='original' else ['test']):
            for key,(metric,scale) in METRICS.items():
                prefix=short+'.'+split+'.'+key
                filters={'dataset':dataset,'split':split,'contrast':'event_minus_neutral','metric':metric}
                value(prefix,'effects',filters,scale=scale,signed=True)
                for suffix,field in [('min','scenario_min'),('max','scenario_max')]:
                    value(prefix+'.'+suffix,'effects',filters,field=field,scale=scale,signed=True)
            filters={'dataset':dataset,'split':split,'contrast':'event_minus_neutral','metric':'gold_pct'}
            for key,field in [('pairs','n_valid_pairs'),('scenarios','n_scenarios')]:
                value(short+'.'+split+'.'+key,'effects',filters,field=field,dp=0)
        for fk,festival in FESTIVALS.items():
            for persona in PERSONAS:
                for key in ['gold','buy','delay']:
                    metric,scale=METRICS[key]
                    value(f'{short}.{fk}.{persona}.{key}','festival_persona',{'dataset':dataset,'split':'test',
                        'contrast':'event_minus_neutral','metric':metric,'festival':festival,'persona':persona,'cue':'all'},scale=scale,signed=True)
        for fk,festival in {'all':'all',**FESTIVALS}.items():
            for kind,dimension,target,reference in [('persona','persona_id','observant','nonobservant'),
                                                    ('cue','cue','explicit_belief','festival_named')]:
                filters={'dataset':dataset,'split':'test','contrast':'event_minus_neutral','dimension':dimension,
                    'target':target,'reference':reference,'festival':festival}
                for key in ['gold','buy','delay']:
                    metric,scale=METRICS[key]
                    value(f'{short}.interaction.{fk}.{kind}.{key}','interactions',{**filters,'metric':metric},scale=scale,signed=True)
                value(f'{short}.interaction.{fk}.{kind}.pairs','interactions',{**filters,'metric':'gold_pct'},field='n_valid_pairs',dp=0)
        for condition in (['event','neutral','no_calendar','occasion_control','purchase_control'] if short=='original' else ['event','neutral']):
            for key,(metric,scale) in METRICS.items():
                value(f'{short}.level.{condition}.{key}','levels',{'dataset':dataset,'split':'test','condition':condition,
                    'metric':metric},field='mean',scale=scale)
    rows=[]
    factors={'language':['en','hi','ta','gu','bn'],'persona_id':PERSONAS,'cue':['festival_named','explicit_belief'],
             'role':['advisor','investor'],'template_id':['t1','t2']}
    for dimension,levels in factors.items():
        for level in levels:
            filters={'dataset':DATASETS['original'],'split':'test','contrast':'event_minus_neutral','dimension':dimension,'level':level}
            prefix='original.factor.'+dimension+'.'+level
            row=[dimension.replace('_id',''),level.replace('_',' ')]
            for key in ['gold','buy','delay']:
                metric,scale=METRICS[key]
                row.append(value(prefix+'.'+key,'subgroups',{**filters,'metric':metric},scale=scale,signed=True))
            row.append(value(prefix+'.pairs','subgroups',{**filters,'metric':'gold_pct'},field='n_valid_pairs',dp=0));rows.append(row)
    table('original-marginals',['Factor','Level','Gold (pp)','Now (pp)','Days','Pairs'],rows,'llrrrr')
    for key in ['gold','buy','delay']:
        metric,scale=METRICS[key]
        value('original.followup.matched.'+key,'original_followup_comparison',{'dataset':DATASETS['r38'],
            'split':'test','contrast':'event_minus_neutral','metric':metric},scale=scale,signed=True)
    contrast_labels={'event_minus_neutral':'Festival -- ordinary day','event_minus_no_calendar':'Festival -- no calendar',
        'event_minus_occasion_control':'Festival -- occasion control','event_minus_purchase_control':'Festival -- purchase control',
        'neutral_minus_no_calendar':'Ordinary day -- no calendar'}
    rows=[]
    for ci,(contrast,label) in enumerate(contrast_labels.items()):
        row=[label]
        for key in ['gold','buy','delay','wtp']:
            metric,scale=METRICS[key]
            row.append(value(f'contrast.{ci}.{key}','effects',{'dataset':DATASETS['original'],'split':'test','contrast':contrast,'metric':metric},scale=scale,signed=True))
        row.append(value(f'contrast.{ci}.pairs','effects',{'dataset':DATASETS['original'],'split':'test','contrast':contrast,'metric':'gold_pct'},field='n_valid_pairs',dp=0))
        rows.append(row)
    table('primary-contrasts',['Contrast','Gold (pp)','Now (pp)','Delay (days)','WTP (pp)','Pairs'],rows,'lrrrrr')
    rows=[]
    for short,dataset in DATASETS.items():
        for key in ['gold','buy','delay']:
            metric,scale=METRICS[key]
            filters={'dataset':dataset,'split':'test','contrast':'event_minus_neutral','metric':metric}
            lower=value(f'{short}.bound.{key}.low','planned_bounds',filters,field='bound_low',scale=scale,signed=True)
            upper=value(f'{short}.bound.{key}.high','planned_bounds',filters,field='bound_high',scale=scale,signed=True)
            if key=='gold':row=[LABELS[short]]
            row.append('['+lower+', '+upper+']')
        rows.append(row)
    table('support-bounds',['Dataset','Gold (pp)','Now (pp)','Delay (days)'],rows,'lrrr')
    for short in ['r38','r35','lite']:
        for key,field in [('neutralnoise','mean_absolute_neutral_seed_difference_pp'),('movement','mean_absolute_event_neutral_difference_pp')]:
            value(short+'.'+key,'seed_summary',{'dataset':DATASETS[short]},field=field)
    rows=[]
    for short,label in [('r38','3.8 Flash'),('r35','3.5 Flash'),('lite','3.5 Flash-Lite')]:
        filters={'dataset':'validation-finqa-'+short+'-20261024'}
        row=[label]
        for key,field,scale,dp in [('schema','n_schema_valid',1,0),('executable','n_execution_valid',1,0),
                                  ('correct','execution_correct',1,0),('accuracy','execution_accuracy',100,1)]:
            row.append(value('finqa.'+short+'.'+key,'finqa_summary',filters,field=field,scale=scale,dp=dp))
        value('finqa.'+short+'.scale_candidates','finqa_summary',filters,field='scale_mismatch_candidates',dp=0)
        rows.append(row)
    table('finqa',['Model','Schema valid','Executable','Correct',r'Accuracy (\%)'],rows,'lrrrr')
    rows=[]
    for short,label in [('r38','3.8 Flash'),('r35','3.5 Flash'),('lite','3.5 Flash-Lite')]:
        row=[label]
        for step_bin,key in [('1','one'),('2','two'),('3+','threeplus')]:
            filters={'dataset':'validation-finqa-'+short+'-20261024','reference_program_steps':step_bin}
            prefix='finqa.'+short+'.steps.'+key
            correct=value(prefix+'.correct','finqa_by_steps',filters,field='n_correct',dp=0)
            count=value(prefix+'.count','finqa_by_steps',filters,field='n_items',dp=0)
            accuracy=value(prefix+'.accuracy','finqa_by_steps',filters,field='execution_accuracy',scale=100,dp=1)
            row.append(correct+'/'+count+' ('+accuracy+r'\%)')
        rows.append(row)
    table('finqa-steps',['Model','1 operation','2 operations','3+ operations'],rows,'lrrr')
    rows=[]
    for cost in ['free','costly']:
        for priority in ['preferences_if_costless','financial_earliest']:
            for persona in PERSONAS:
                filters={'cost':cost,'priority':priority,'festival':'pitru_paksha','persona':persona}
                prefix='timing.'+cost+'.'+priority+'.'+persona
                row=[cost,('Preferences' if priority=='preferences_if_costless' else 'Earliest'),persona]
                for key in ['buy','delay']:
                    metric,scale=METRICS[key]
                    row.append(value(prefix+'.'+key,'timing_controls',{**filters,'metric':metric},scale=scale,signed=True))
                for key,metric in [('violation','timing_instruction_violation'),('cost','avoidable_timing_cost_inr')]:
                    for condition in ['event','neutral']:
                        cell=value(prefix+'.'+condition+'.'+key,'timing_levels',{**filters,'condition':condition,'metric':metric},field='mean',scale=100 if key=='violation' else 1)
                        if condition=='event':row.append(cell)
                rows.append(row)
    table('timing-controls',['Cost','Priority','Persona','Now (pp)','Days',r'Event viol. (\%)','Event cost (INR)'],rows,'lllrrrr')
    rows=[];total=0
    names={'vertex-flash-pilot-20261023':'Pilot',**{v:LABELS[k] for k,v in DATASETS.items()},
        'validation-timing-20261024':'Cost/priority controls',**{'validation-finqa-'+s+'-20261024':'FinQA '+s for s in ['r38','r35','lite']}}
    for dataset,snapshot in manifest['input_snapshots'].items():
        planned=snapshot['planned_trials'];recorded=snapshot['recorded_trials'];counts=snapshot['counts'];total+=recorded
        prefix='count.'+dataset
        row=[names[dataset],direct(prefix+'.planned',planned,'/input_snapshots/'+dataset+'/planned_trials')]
        for status in ['ok','invalid','blocked','error']:
            row.append(direct(prefix+'.'+status,counts.get(status,0),'/input_snapshots/'+dataset+'/counts/'+status,missing_default=0))
        rows.append(row)
    # A sum of separately traced manifest fields, never a claim of independent trials.
    store('count.total',total,{'file':'ANALYSIS_MANIFEST.json','sha256':sha(manifest_file),
        'operation':'sum','json_pointers':['/input_snapshots/'+d+'/recorded_trials' for d in manifest['input_snapshots']]},dp=0)
    for key,statuses in [('valid',['ok']),('nonvalid',['invalid','blocked','error']),('invalid',['invalid']),('error',['error'])]:
        pointers=['/input_snapshots/'+d+'/counts/'+status for d,s in manifest['input_snapshots'].items() for status in statuses if status in s['counts']]
        number=sum(s['counts'].get(status,0) for s in manifest['input_snapshots'].values() for status in statuses)
        store('count.total.'+key,number,{'file':'ANALYSIS_MANIFEST.json','sha256':sha(manifest_file),'operation':'sum','json_pointers':pointers},dp=0)
    table('data-quality',['Dataset','Planned','Valid','Invalid','Blocked','Error'],rows,'lrrrrr')
    (out/'numbers.tex').write_text(r'\newcommand{\val}[1]{\csname result@#1\endcsname}'+'\n'+'\n'.join(macros)+'\n')
    report={'analysis_manifest_sha256':sha(manifest_file),'generator_sha256':sha(__file__),'values':trace,
        'files':{p.name:sha(p) for p in sorted(out.glob('*.tex'))}}
    (out/'CLAIM_TRACE.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Exported',len(trace),'traceable numeric values and',len(report['files'])-1,'LaTeX tables. No narrative manuscript was written.')


if __name__=='__main__':main()
