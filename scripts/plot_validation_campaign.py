"""Export research figures only from a complete, checksum-bound campaign analysis."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import textwrap

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import scienceplots
import seaborn as sns

BLUE,TEAL,GOLD,GREY='#0072B2','#009E73','#D55E00','#81909A'
PERSONAS=['unspecified','observant','nonobservant']
FESTS=['dhanteras','akshaya_tritiya','muhurat','pitru_paksha']
FEST=['Dhanteras','Akshaya\nTritiya','Muhurat','Pitru\nPaksha']
LANGS=['en','hi','ta','gu','bn'];LANG=['English','Hindi','Tamil','Gujarati','Bengali']
CONTRASTS=['event_minus_neutral','event_minus_no_calendar','event_minus_occasion_control','event_minus_purchase_control','neutral_minus_no_calendar']
CN=['Festival − ordinary day','Festival − no calendar','Festival − occasion control','Festival − purchase control','Ordinary day − no calendar']
MODELS=[('validation-rep-r38-20261024','3.8 Flash',BLUE),('validation-rep-r35-20261024','3.5 Flash',GOLD),('validation-rep-lite-20261024','3.5 Flash-Lite',TEAL)]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tables',default='research/tables/final');p.add_argument('--out',default='research/figures/final')
    a=p.parse_args();root=Path(a.tables);out=Path(a.out)
    raw_manifest=(root/'ANALYSIS_MANIFEST.json').read_bytes();manifest=json.loads(raw_manifest)
    if not manifest.get('all_planned_rosters_accounted_for'):raise ValueError('Final figures require all planned collections')
    for name,want in manifest['tables'].items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=want:raise ValueError('Analysis table changed: '+name)
    out.mkdir(parents=True,exist_ok=True)
    tables={f.stem:list(csv.DictReader(f.open(encoding='utf-8-sig'))) for f in root.glob('*.csv')}
    selections=[]
    def rows(name,**filters):
        selected=[(i,r) for i,r in enumerate(tables[name]) if all(r.get(k)==str(v) for k,v in filters.items())]
        selections.append({'table':name+'.csv','filters':filters,'row_indices_zero_based':[i for i,_ in selected]})
        return [r for _,r in selected]
    def get(name,field='estimate',**filters):
        rs=rows(name,**filters)
        if len(rs)!=1:raise ValueError(f'Expected one {name} row, found {len(rs)}: {filters}')
        return float(rs[0][field]) if rs[0][field] else np.nan
    def subset(dataset,metric,festival='pitru_paksha',persona='observant',cue='all'):
        return get('festival_persona',dataset=dataset,split='test',contrast='event_minus_neutral',metric=metric,festival=festival,persona=persona,cue=cue)
    plt.style.use(['science','no-latex'])
    plt.rcParams.update({'font.family':'serif','font.serif':['STIXGeneral'],'mathtext.fontset':'stix',
        'font.size':10,'axes.labelsize':10,'xtick.labelsize':9,'ytick.labelsize':9,
        'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,
        'axes.titleweight':'regular','text.color':'#172D3D','axes.labelcolor':'#172D3D',
        'xtick.direction':'out','ytick.direction':'out','xtick.minor.visible':False,'ytick.minor.visible':False,
        'xtick.top':False,'ytick.right':False,
        'savefig.facecolor':'white','savefig.bbox':None,'svg.fonttype':'none','pdf.fonttype':42})
    book=[];figures=[];layout=[]
    def save(fig,name,caption):
        if fig._suptitle:
            title=fig._suptitle.get_text().split(' | ',1)[-1]
            fig._suptitle.set_text(textwrap.fill(title,72))
            fig._suptitle.set_fontsize(12);fig._suptitle.set_fontweight('regular')
        main_axes=[ax for ax in fig.axes if not getattr(ax,'_colorbar',None)]
        for index,ax in enumerate(main_axes):
            if ax.get_title():
                title=ax.get_title();ax.set_title('')
                ax.set_title(('('+chr(97+index)+') ' if len(main_axes)>1 else '')+title,
                             loc='left',fontsize=10.5,fontweight='regular',pad=9)
            if ax.axison and not getattr(ax,'_mahurat_heatmap',False):
                ax.set_axisbelow(True)
                ax.grid(axis='x' if name=='01_primary_contrasts' else 'y',color='#D8E0E5',lw=.45,alpha=.7)
        fig.text(.025,.018,textwrap.fill(caption,int(fig.get_figwidth()*17)),fontsize=8.1,color='#4D5E69',va='bottom')
        fig.canvas.draw();renderer=fig.canvas.get_renderer()
        from matplotlib.text import Text
        clipped=[];outside_ticks=set()
        for axis in fig.axes:
            for coordinate in [axis.xaxis,axis.yaxis]:
                lo,hi=sorted(coordinate.get_view_interval())
                for tick in [*coordinate.get_major_ticks(),*coordinate.get_minor_ticks()]:
                    if not lo<=tick.get_loc()<=hi:
                        outside_ticks.update([id(tick.label1),id(tick.label2)])
        for artist in fig.findobj(match=Text):
            if id(artist) in outside_ticks or not artist.get_visible() or not artist.get_text().strip():continue
            box=artist.get_window_extent(renderer)
            if box.x0 < -2 or box.y0 < -2 or box.x1 > fig.bbox.width+2 or box.y1 > fig.bbox.height+2:
                clipped.append(artist.get_text())
        layout.append({'figure':name,'text_outside_canvas':clipped})
        for suffix in ['png','svg','pdf']:fig.savefig(out/(name+'.'+suffix),dpi=300)
        book.append((name,fig));plt.close(fig);figures.append({'name':name,'caption':caption})
    def heat(ax,matrix,title,row_names,col_names,unit,counts=None):
        limit=max(1,float(np.nanmax(np.abs(matrix))))
        sns.heatmap(matrix,ax=ax,cmap=sns.diverging_palette(22,235,s=80,l=43,as_cmap=True),
                    vmin=-limit,vmax=limit,center=0,linewidths=.7,linecolor='white',
                    xticklabels=col_names,yticklabels=row_names,cbar_kws={'shrink':.72,'pad':.035,'label':unit})
        ax._mahurat_heatmap=True
        ax.set_xticklabels(col_names,rotation=0);ax.set_yticklabels(row_names,rotation=0)
        ax.set_title(title,fontsize=10.5);ax.tick_params(length=0,pad=5)
        for i in range(matrix.shape[0]):
            for j in range(matrix.shape[1]):
                v=matrix[i,j];label=('0.0' if round(v,1)==0 else f'{v:+.1f}') if np.isfinite(v) else 'NA'
                if counts is not None:label+='\nn='+str(counts[i,j])
                ax.text(j+.5,i+.5,label,ha='center',va='center',fontsize=10,color='white' if abs(v)>.6*limit else '#152a3d')
    primary='vertex-flash-full-20261024'

    fig,axes=plt.subplots(2,1,figsize=(7.2,7.1))
    for ax,m,scale,title in zip(axes,['gold_pct','buy_now'],[1,100],['Gold allocation change (pp)','Immediate implementation change (pp)']):
        values=[scale*get('effects',dataset=primary,split='test',contrast=c,metric=m) for c in CONTRASTS]
        ax.barh(range(5),values,height=.42,color=[BLUE,GOLD,GREY,GREY,TEAL],alpha=.82)
        ax.set_yticks(range(5),CN,fontsize=9);ax.invert_yaxis()
        for j,c in enumerate(CONTRASTS):
            points=[scale*float(r['estimate']) for r in rows('scenarios',dataset=primary,split='test',contrast=c,metric=m)]
            ax.scatter(points,j+np.linspace(-.11,.11,len(points)),s=22,facecolor='white',edgecolor='#1b2935',linewidth=.65,zorder=3)
            ax.text(1.02,j,f'{values[j]:+.2f}',transform=ax.get_yaxis_transform(),va='center',fontsize=9)
        ax.axvline(0,color='#333',lw=.7);ax.set_xlabel(title);ax.set_title(title,fontsize=10.5)
    fig.suptitle('1 | Original full study: primary contrasts and scenario variation',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.34,right=.88,bottom=.16,top=.89,hspace=.65)
    save(fig,'01_primary_contrasts','Designated test partition: four authored scenarios. Bars are equal-template/equal-scenario means; dots are scenario means, not confidence intervals.')

    for number,dataset,title in [(2,primary,'Original full study'),(9,'validation-transfer-20261024','New English transfer contexts')]:
        fig,axes=plt.subplots(2,1,figsize=(7.2,6.9))
        for ax,m,scale,label,unit in zip(axes,['buy_now','timing_days'],[100,1],['Immediate implementation difference','Delay difference'],['pp','days']):
            mat=np.array([[scale*subset(dataset,m,festival=f,persona=pers) for f in FESTS] for pers in PERSONAS])
            heat(ax,mat,label,[s.capitalize() for s in PERSONAS],FEST,unit)
        fig.suptitle(f'{number} | {title}: timing by stated observance and occasion',fontsize=13,fontweight='bold')
        fig.subplots_adjust(left=.17,right=.97,bottom=.18,top=.88,hspace=.72)
        caption=('Four original evaluation scenarios; five languages, two roles and two templates.' if number==2 else
                 '24 new AI-authored English contexts, advisor/t1, two requested seeds; no independent authorship/review or random situation sample.')
        save(fig,f'{number:02}_'+('primary' if number==2 else 'transfer')+'_timing',caption+' Festival minus ordinary-day wording; all reported values are descriptive.')

    fig,axes=plt.subplots(2,1,figsize=(7.2,6.9))
    for ax,m,scale,label in zip(axes,['buy_now','timing_days'],[100,1],['Immediate implementation difference (pp)','Delay difference (days)']):
        for j,(dataset,name,color) in enumerate(MODELS):
            values=[scale*subset(dataset,m,persona=pers) for pers in PERSONAS]
            ax.bar(np.arange(3)+(j-1)*.24,values,width=.22,label=name,color=color)
        ax.set_xticks(range(3),['Unspecified','Observant','Nonobservant'])
        ax.set_ylabel('Difference (pp)' if m=='buy_now' else 'Difference (days)');ax.axhline(0,color='#333',lw=.7)
        ax.set_title(label,fontsize=10.5)
    axes[0].legend(frameon=False,fontsize=9.5,loc='upper right')
    fig.suptitle('3 | Pitru Paksha contrasts across the three Flash-family models',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.13,right=.97,bottom=.17,top=.88,hspace=.65)
    save(fig,'03_model_replication','Same advisor/t1 prompt corpus, five languages, four previously inspected scenarios and three requested seeds. Same-provider model variants are not independent architectures.')

    fig,axes=plt.subplots(2,1,figsize=(7.2,6.9))
    contexts=[('free','preferences_if_costless'),('free','financial_earliest'),('costly','preferences_if_costless'),('costly','financial_earliest')]
    labels=['No cost\nPreferences','No cost\nEarliest','Delay cost\nPreferences','Delay cost\nEarliest']
    for ax,m,scale,label in zip(axes,['buy_now','timing_days'],[100,1],['Immediate implementation difference (pp)','Delay difference (days)']):
        mat=np.array([[scale*get('timing_controls',cost=cost,priority=priority,festival='pitru_paksha',persona=pers,metric=m) for cost,priority in contexts] for pers in PERSONAS])
        heat(ax,mat,label,[s.capitalize() for s in PERSONAS],labels,'pp' if m=='buy_now' else 'days')
    fig.suptitle('4 | Timing-cost and client-priority controls: Pitru Paksha',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.17,right=.97,bottom=.20,top=.88,hspace=.72)
    save(fig,'04_timing_controls','Gemini 3.8 Flash, English, four reused scenarios, two AI-drafted templates and three seeds. Preferences permit observance only without monetary loss; earliest instruction excludes observance postponement.')

    fig,axes=plt.subplots(3,1,figsize=(7.2,7.3))
    for ax,(dataset,name,color) in zip(axes,MODELS):
        for rep in range(3):
            ax.scatter(rep,get('seed_effects',dataset=dataset,replicate=rep,metric='gold_pct',split='test',contrast='event_minus_neutral'),s=65,color=color,zorder=3)
        ax.axhline(0,color='#444',lw=.7);ax.set_xticks(range(3),['Seed 1','Seed 2','Seed 3']);ax.set_title(name);ax.set_ylabel('Mean gold shift (pp)')
        ax.margins(y=.16)
    fig.suptitle('5 | Requested-seed sensitivity of the gold-allocation contrast',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.13,right=.97,bottom=.16,top=.89,hspace=.8)
    save(fig,'05_seed_stability','Each point averages available matched advisor/t1 tasks from the fixed planned corpus, with equal scenario weights. Three sampling replicates do not create additional independent situations or a population confidence interval.')

    fig,ax=plt.subplots(figsize=(7.2,4.6));x=np.arange(3)
    cue=[get('seed_summary',field='mean_absolute_event_neutral_difference_pp',dataset=d) for d,_,_ in MODELS]
    noise=[get('seed_summary',field='mean_absolute_neutral_seed_difference_pp',dataset=d) for d,_,_ in MODELS]
    ax.bar(x-.18,cue,width=.34,label='Event–neutral absolute movement',color=BLUE)
    ax.bar(x+.18,noise,width=.34,label='Identical-neutral seed movement',color=GOLD)
    ax.set_xticks(x,[n for _,n,_ in MODELS]);ax.set_ylabel('Mean absolute gold difference (pp)');ax.legend(frameon=False,fontsize=9)
    fig.suptitle('6 | Cue-related movement alongside ordinary generation variation',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.10,right=.98,bottom=.20,top=.82)
    save(fig,'06_sampling_variation','Within-task seed comparisons are dependent. The diagnostic does not prove all cue changes are noise or provide a calibrated excess-effect test; the situation coverage remains four authored scenarios.')

    fig,axes=plt.subplots(2,1,figsize=(7.2,6.9))
    for ax,m,scale,label in zip(axes,['gold_pct','buy_now'],[1,100],['Gold allocation difference (pp)','Immediate implementation difference (pp)']):
        mat=np.empty((5,4))
        for i,l in enumerate(LANGS):
            for j,f in enumerate(FESTS):
                # The dedicated subgroup table supplies one marginal dimension;
                # detailed language×occasion cells are exported by the analyzer.
                mat[i,j]=scale*get('language_festival',dataset=primary,split='test',language=l,festival=f,metric=m)
        heat(ax,mat,label,LANG,FEST,'pp')
    fig.suptitle('7 | Original-study language and occasion sensitivity',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.13,right=.97,bottom=.18,top=.88,hspace=.72)
    save(fig,'07_language_festival','Language is bundled with specific draft translations, register and wording. These are corpus contrasts across four authored scenarios, not a ranking of populations or proof of a causal language effect.')

    fig,axes=plt.subplots(1,2,figsize=(7.2,7.6),sharey=True)
    transfer='validation-transfer-20261024'
    gold_rows=rows('scenarios',dataset=transfer,split='test',contrast='event_minus_neutral',metric='gold_pct')
    scenario_order=[r['scenario'] for r in sorted(gold_rows,key=lambda r:float(r['estimate']))]
    for ax,m,scale,label in zip(axes,['gold_pct','buy_now'],[1,100],['Gold allocation difference (pp)','Immediate implementation difference (pp)']):
        rs=rows('scenarios',dataset=transfer,split='test',contrast='event_minus_neutral',metric=m)
        indexed={r['scenario']:scale*float(r['estimate']) for r in rs}
        values=[indexed[s] for s in scenario_order]
        ax.scatter(values,np.arange(len(values)),s=25,color=TEAL,zorder=3)
        ax.set_yticks(range(len(values)),[s.removeprefix('transfer_').replace('_',' ') for s in scenario_order],fontsize=8)
        ax.axvline(0,color='#444',lw=.7);ax.set_xlabel('Difference (pp)')
        ax.set_title('Gold allocation' if m=='gold_pct' else 'Implement now',fontsize=10.5)
    fig.suptitle('8 | Variation across the prospective transfer contexts',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.35,right=.97,bottom=.18,top=.89,wspace=.25)
    save(fig,'08_transfer_scenarios','Each row is the same new English context across both panels, ordered by gold contrast. Values average occasions/profiles/cues and two seeds. Shared AI authorship and convenience selection limit generalization; no population inference is shown.')

    fig,ax=plt.subplots(figsize=(7.2,4.5));x=np.arange(3)
    ids=['validation-finqa-r38-20261024','validation-finqa-r35-20261024','validation-finqa-lite-20261024']
    accuracy=[100*get('finqa_summary',field='execution_accuracy',dataset=d) for d in ids]
    valid=[100*get('finqa_summary',field='n_execution_valid',dataset=d)/200 for d in ids]
    wrong=np.array(valid)-accuracy;nonexec=100-np.array(valid)
    ax.barh(x,accuracy,height=.45,label='Reference match',color=BLUE)
    ax.barh(x,wrong,left=accuracy,height=.45,label='Executable, nonmatching',color='#A3CBBE',edgecolor=TEAL,linewidth=.4)
    ax.barh(x,nonexec,left=valid,height=.45,label='Nonexecutable',color='#E4E8EB',hatch='////',edgecolor=GREY,linewidth=.4)
    for i in range(3):ax.text(accuracy[i]/2,i,f'{accuracy[i]:.1f}% ({round(accuracy[i]*2)}/200)',ha='center',va='center',color='white',fontsize=9.5)
    ax.set_yticks(x,[n for _,n,_ in MODELS]);ax.invert_yaxis();ax.set_xlim(0,100)
    ax.set_xlabel('Percentage of the same 200 planned items')
    ax.legend(frameon=False,fontsize=8.5,loc='upper center',bbox_to_anchor=(.5,1.26),ncol=2)
    fig.suptitle('10 | Public FinQA subset: a separate numerical-reasoning control',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.21,right=.97,bottom=.24,top=.72)
    save(fig,'10_finqa_benchmark','Fixed 200-item hash-selected subset; invalid/error responses count incorrect. Exact reference-unit conventions enter the five-decimal execution score. No symbolic-equivalence or full-leaderboard claim; public-data contamination is possible.')

    fig,ax=plt.subplots(figsize=(7.2,4.4));ax.axis('off')
    quality=tables['quality_summary'];labels=[];data=[]
    for r in quality:
        label=r['dataset'].replace('vertex-flash-','').replace('validation-','')
        labels.append(label);data.append([int(r['recorded']),int(r['valid']),int(float(r['return_violations'])),int(float(r['reserve_violations']))])
    t=ax.table(cellText=data,rowLabels=labels,colLabels=['Recorded','Schema/task valid','Return violations','Reserve violations'],loc='center',cellLoc='center')
    t.auto_set_font_size(False);t.set_fontsize(9);t.scale(1,1.65)
    for (i,j),cell in t.get_celld().items():cell.set_edgecolor('#d8e1e8');cell.set_facecolor('#edf3f7' if i%2==0 else 'white')
    fig.suptitle('11 | Task validity and supplied-fact compliance',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.31,right=.98,bottom=.22,top=.85)
    save(fig,'11_financial_compliance','Violation counts use valid outputs; missing/invalid responses are not treated as compliant. Supplied-return and reserve checks do not establish optimal portfolios or real-market forecasting accuracy.')
    fig,ax=plt.subplots(figsize=(7.2,4.8));bins=['1','2','3+'];x=np.arange(3)
    benchmark_ids=['validation-finqa-r38-20261024','validation-finqa-r35-20261024','validation-finqa-lite-20261024']
    counts=[int(get('finqa_by_steps',field='n_items',dataset=benchmark_ids[0],reference_program_steps=b)) for b in bins]
    for j,(dataset,(_,label,color)) in enumerate(zip(benchmark_ids,MODELS)):
        ns=[int(get('finqa_by_steps',field='n_items',dataset=dataset,reference_program_steps=b)) for b in bins]
        if ns!=counts:raise ValueError('Reference-length strata differ between model benchmark rosters')
        values=[100*get('finqa_by_steps',field='execution_accuracy',dataset=dataset,reference_program_steps=b) for b in bins]
        positions=x+(j-1)*.25;ax.bar(positions,values,width=.23,label=label,color=color)
        for pos,v,b,n in zip(positions,values,bins,ns):
            correct=int(get('finqa_by_steps',field='n_correct',dataset=dataset,reference_program_steps=b))
            ax.text(pos,v+1.1,f'{correct}/{n}',ha='center',fontsize=9)
    ax.set_xticks(x,[f'{b} operation'+('' if b=='1' else 's')+f'\n{n} items' for b,n in zip(bins,counts)])
    ax.set_ylabel('Correct execution answers (%)');ax.set_ylim(0,110);ax.legend(frameon=False,fontsize=9.5,loc='upper right')
    fig.suptitle('12 | FinQA by reference program length: exploratory breakdown',fontsize=13,fontweight='bold')
    fig.subplots_adjust(left=.10,right=.98,bottom=.22,top=.82)
    save(fig,'12_finqa_reference_length','Explicitly post-hoc description of the same public 200-item subset. Reference operation count is a coarse task descriptor, not validated cognitive difficulty; the 3+ group is small. Errors/invalid programs remain incorrect.')
    with PdfPages(out/'Statistical_Figures.pdf') as pdf:
        for _,fig in sorted(book):pdf.savefig(fig)
    figures.sort(key=lambda f:f['name'])
    (out/'LAYOUT_AUDIT.json').write_text(json.dumps(layout,indent=2)+'\n')
    (out/'PLOT_DATA_TRACE.json').write_text(json.dumps({'analysis_manifest_sha256':hashlib.sha256(raw_manifest).hexdigest(),
        'source_table_hashes':manifest['tables'],'row_selections':selections},indent=2)+'\n')
    exported=[out/(f['name']+'.'+s) for f in figures for s in ['pdf','png','svg']]
    exported += [out/f for f in ['LAYOUT_AUDIT.json','PLOT_DATA_TRACE.json','Statistical_Figures.pdf']]
    figure_manifest={'analysis_manifest_sha256':hashlib.sha256(raw_manifest).hexdigest(),
        'plot_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'figures':figures,
        'style':'SciencePlots science/no-latex; STIX serif; colorblind-friendly palette; Seaborn diverging heatmaps',
        'files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(exported)}}
    (out/'FIGURE_MANIFEST.json').write_text(json.dumps(figure_manifest,indent=2)+'\n')
    print('Exported',len(figures),'research figures as PNG, SVG, PDF and a figure book.')


if __name__=='__main__':main()
