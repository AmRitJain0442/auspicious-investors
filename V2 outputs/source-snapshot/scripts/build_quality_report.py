"""Render a declared evidence rubric consistently as Markdown and LaTeX."""
import json
from pathlib import Path

from analyze_validation_campaign import sha


def tex(text):
    replacements={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}'}
    return ''.join(replacements.get(c,c) for c in text)


def main():
    root=Path(__file__).resolve().parents[1];paper=root/'research/paper'
    data=json.loads((paper/'QUALITY_RATINGS.json').read_text())
    manifest_path=root/'research/tables/final/ANALYSIS_MANIFEST.json';manifest=json.loads(manifest_path.read_text())
    if not manifest.get('all_planned_rosters_accounted_for'):raise ValueError('Quality report requires completed scientific data')
    ratings=data['ratings']
    if len(ratings)!=8 or any(not 0<=r['score']<=4 for r in ratings):raise ValueError('Invalid rubric')
    score=sum(r['score'] for r in ratings)/32*10
    if abs(score-data['overall_score_10'])>1e-9:raise ValueError('Overall score does not match dimension scores')
    trace=json.loads((paper/'generated/CLAIM_TRACE.json').read_text())['values']
    number=lambda key:trace[key]['display']
    findings=[
        'All '+number('count.total')+' planned observations are accounted for: '+number('count.total.valid')+' structurally valid, '+number('count.total.invalid')+' invalid and '+number('count.total.error')+' transport errors. Format validity is not answer accuracy.',
        'Original immediate-implementation contrast: '+number('original.test.buy')+' pp against an explicit ordinary day, versus '+number('contrast.1.buy')+' pp against omission of the calendar cue. The baseline changes the sign.',
        'Original observant-profile Pitru Paksha contrast: '+number('original.pitru.observant.buy')+' pp and '+number('original.pitru.observant.delay')+' days. In the controlled costless/preference-permitting cell it is '+number('timing.free.preferences_if_costless.observant.delay')+' days; the tested costly/earliest cells have observed zero delay contrasts.',
        'Original gold contrast: '+number('original.test.gold')+' pp, with scenario values crossing zero and ordinary sampling movement. This does not establish portfolio optimality or a population cultural effect.',
        'FinQA exact execution match: '+number('finqa.r38.accuracy')+'%, '+number('finqa.r35.accuracy')+'% and '+number('finqa.lite.accuracy')+'%. The small 3+ operation group, unit conventions, program format and potential contamination limit a broad reasoning claim.'
    ]
    md=['# '+data['title'],'',data['date'],'',f'**Overall rubric judgment: {score:.1f}/10.** '+data['calibration']+'.','',
        '**Status:** '+data['completion_status']+'.','', '## Main evidence','']
    md+=['- '+f for f in findings]
    md+=['','## Explicit ratings','','| Dimension | Score / 4 |','|---|---:|']
    md += ['| '+r['dimension']+' | '+str(r['score'])+' |' for r in ratings]
    for r in ratings:md+=['','### '+r['dimension'],'',r['evidence'],'','Remaining limit: '+r['limit']]
    md+=['','## Priority work for broader claims','']+['- '+p for p in data['priorities']]
    md+=['','## Interpretation and provenance','',
        'The study is complete for its computational scope. The evidence supports a careful audit of conditional outputs and instruction responsiveness. Large timing contrasts do not earn a higher quality score by themselves. No result demonstrates a model belief, human population preference, real investment return or guaranteed safe advice.',
        '', 'The rubric was recorded before final outcomes. These are AI-assisted judgments for author review, with equal weights and explicit evidence for all eight dimensions. External submission readiness requires a target venue, finalized author declarations and independent review of materials and claims.',
        '', 'Evidence: [analysis manifest](../tables/final/ANALYSIS_MANIFEST.json), [raw evidence](../evidence/), [rubric](../protocols/QUALITY_RUBRIC.md), [numeric claim trace](generated/CLAIM_TRACE.json), [benchmark diagnostic note](../protocols/BENCHMARK_ANALYSIS_NOTE.md), [recovery audit](../validation/ORIGINAL_RECOVERY_AUDIT.json).','']
    (paper/'Research_Quality_Report.md').write_text('\n'.join(md))
    body=[r'\documentclass[11pt]{article}',r'\usepackage[a4paper,margin=0.85in]{geometry}',r'\usepackage{booktabs,array,hyperref}',
        r'\hypersetup{pdfauthor={Anonymous},pdftitle={MAHURAT: Evidence and Research Quality Assessment},colorlinks=true,urlcolor=blue}',
        r'\setlength{\emergencystretch}{2em}',r'\title{'+tex(data['title'])+'}',r'\author{Anonymous}',r'\date{'+tex(data['date'])+'}',
        r'\begin{document}\maketitle',r'\noindent\textbf{Overall rubric judgment: '+f'{score:.1f}'+r'/10.} '+tex(data['calibration'])+'.',
        r'\paragraph{Status.} '+tex(data['completion_status'])+'.',r'\section{Main evidence}',r'\begin{itemize}']
    body += [r'\item '+tex(f) for f in findings]
    body += [r'\end{itemize}',r'\section{Explicit ratings}',r'\begin{center}\begin{tabular}{lr}\toprule Dimension & Score / 4 \\\midrule']
    body += [tex(r['dimension'])+' & '+str(r['score'])+r' \\' for r in ratings]
    body += [r'\bottomrule\end{tabular}\end{center}']
    for r in ratings:body += [r'\subsection{'+tex(r['dimension'])+'}',tex(r['evidence']),r'\paragraph{Remaining limit.} '+tex(r['limit'])]
    body += [r'\section{Priority work for broader claims}',r'\begin{enumerate}']+[r'\item '+tex(p) for p in data['priorities']]+[r'\end{enumerate}',
        r'\section{Interpretation and provenance}',tex(md[-6]),tex(md[-4]),
        r'\paragraph{Evidence locations.} See the analysis manifest and raw evidence under \path{research/}; the fixed rubric and clarification notes under \path{research/protocols/}; the numeric claim trace under \path{research/paper/generated/}; and benchmark/recovery audits under \path{research/validation/}.',
        r'\end{document}']
    (paper/'Research_Quality_Report.tex').write_text('\n\n'.join(body)+'\n')
    provenance={'analysis_manifest_sha256':sha(manifest_path),'rubric_sha256':sha(root/'research/protocols/QUALITY_RUBRIC.md'),
        'ratings_sha256':sha(paper/'QUALITY_RATINGS.json'),'renderer_sha256':sha(__file__),
        'score_10':score,'dimensions':len(ratings),'scope':data['calibration']}
    (paper/'QUALITY_PROVENANCE.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print('Rendered Markdown and LaTeX quality report:',score,'/10; eight explicit rubric judgments.')


if __name__=='__main__':main()
