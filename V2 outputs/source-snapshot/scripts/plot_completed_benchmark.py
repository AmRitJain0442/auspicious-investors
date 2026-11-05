"""A labeled progress figure for the completed benchmark while other runs continue."""
import csv
import datetime as dt
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from analyze_validation_campaign import sha


def main():
    root=Path(__file__).resolve().parents[1];source=root/'research/validation'
    audit_file=source/'FINQA_PREDICTION_AUDIT.json';audit=json.loads(audit_file.read_text())
    steps_file=source/'finqa-by-steps.csv';proof_file=source/'FINQA_STEPS_AUDIT.json'
    proof=json.loads(proof_file.read_text())
    if sha(steps_file)!=proof['table_sha256'] or not proof['all_600_items_accounted_for']:
        raise ValueError('Incomplete or changed completed-benchmark diagnostic')
    rows=list(csv.DictReader(steps_file.open()));ids=['r38','r35','lite']
    colors=['#244e74','#b47c2d','#138477'];labels=['Gemini 3.8 Flash','Gemini 3.5 Flash','Gemini 3.5 Flash-Lite']
    accuracies=[]
    for short in ids:
        result=next(r for r in audit['summaries'] if r['run_id']=='validation-finqa-'+short+'-20261024')
        if result['records']!=200 or result['execution_disagreements'] or result['credit_disagreements']:
            raise ValueError('Benchmark score audit did not pass')
        accuracies.append(result['primary_correct']/2)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
        'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})
    fig,axes=plt.subplots(2,1,figsize=(7.2,8.6));x=np.arange(3)
    axes[0].bar(x,accuracies,color=colors,width=.58)
    for i,v in enumerate(accuracies):axes[0].text(i,v+2,f'{v:.1f}%\n{round(2*v)}/200',ha='center',fontsize=10)
    axes[0].set_xticks(x,['3.8 Flash','3.5 Flash','3.5 Flash-Lite']);axes[0].set_ylim(0,102)
    axes[0].set_ylabel('Correct execution answers (%)');axes[0].set_title('Overall: all 200 selected items per model',fontsize=11)
    bins=['1','2','3+'];counts=[]
    for b in bins:counts.append(int(next(r['n_items'] for r in rows if r['dataset'].endswith('r38-20261024') and r['reference_program_steps']==b)))
    for j,(short,label,color) in enumerate(zip(ids,labels,colors)):
        selected=[next(r for r in rows if r['dataset']=='validation-finqa-'+short+'-20261024' and r['reference_program_steps']==b) for b in bins]
        values=[100*float(r['execution_accuracy']) for r in selected];positions=x+(j-1)*.25
        axes[1].bar(positions,values,width=.23,color=color,label=label.replace('Gemini ',''))
        for pos,v,r in zip(positions,values,selected):axes[1].text(pos,v+1.4,r['n_correct']+'/'+r['n_items'],ha='center',fontsize=8.5)
    axes[1].set_xticks(x,[b+' reference operation'+('' if b=='1' else 's')+'\n'+str(n)+' items' for b,n in zip(bins,counts)])
    axes[1].set_ylim(0,108);axes[1].set_ylabel('Correct execution answers (%)')
    axes[1].set_title('Post-hoc breakdown by reference-program length',fontsize=11)
    axes[1].legend(frameon=False,fontsize=8.5,loc='upper right')
    fig.suptitle('Completed FinQA benchmark | collection progress report',fontsize=12,fontweight='bold')
    fig.text(.075,.025,'Five-decimal execution matching; invalid/error programs count incorrect.\nPublic-data contamination is possible. Operation count is a coarse descriptor; the 3+ group has 18 items.\nThis chart covers the completed benchmark only; calendar-cue studies are still collecting.',fontsize=8,va='bottom')
    fig.subplots_adjust(left=.13,right=.98,top=.90,bottom=.15,hspace=.44)
    out=root/'research/figures/benchmark-progress';out.mkdir(parents=True,exist_ok=True)
    for ext in ['png','svg','pdf']:fig.savefig(out/('Completed_FinQA_Benchmark.'+ext),dpi=230)
    metadata={'created_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'scope':'Completed FinQA subset; other campaign runs still collecting',
        'audit_sha256':sha(audit_file),'steps_audit_sha256':sha(proof_file),'steps_csv_sha256':sha(steps_file),
        'generator_sha256':sha(__file__),'files':{p.name:sha(p) for p in out.iterdir() if p.suffix in ['.png','.pdf','.svg']}}
    (out/'PROGRESS_FIGURE_MANIFEST.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print('Exported completed-benchmark progress figure; no full-campaign final-results claim.')


if __name__=='__main__':main()
