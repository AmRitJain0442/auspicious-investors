"""Compare all retained FinQA predictions with the pinned official execution code.

This audit supplements the frozen bounded-DSL primary score; it never changes
model outputs, replaces scores, or performs symbolic program equivalence.
"""
import argparse
import ast
from collections import Counter
import datetime as dt
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from auspicious.finqa import OPS,execute,normalize
from analyze_validation_campaign import verify_inputs,csvwrite,sha


def main():
    root=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign',default='research/campaign.json',help='Roster JSON with runs[].kind')
    parser.add_argument('--evidence-root',default='research/evidence')
    parser.add_argument('--out',default='research/validation')
    args=parser.parse_args()
    source=root/'research/datasets/finqa-evaluate.py'
    names={'str_to_num','process_row','eval_program','program_tokenization'}
    nodes=[n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in names]
    if len(nodes)!=4:raise ValueError('Pinned evaluator function roster changed')
    for node in ast.walk(ast.Module(body=nodes,type_ignores=[])):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in {'open','eval','exec','__import__','compile'}:
            raise ValueError('Unexpected side effect in reviewed evaluator functions')
    env={'all_ops':sorted(OPS)}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'reviewed-official-finqa-functions','exec'),env)
    campaign=json.loads((root/args.campaign).read_text())
    items=[];summaries=[];inputs={}
    for run in campaign['runs']:
        if run['kind']!='finqa':continue
        snap,roster,records=verify_inputs(root/args.evidence_root/run['run_id'],200)
        inputs[run['run_id']]=snap['compressed_records_sha256'];counts=Counter()
        for record in records:
            trial,result=record['trial'],record['result'];check=normalize(result,trial)
            program=(check.get('payload') or {}).get('program','')
            valid,answer=execute(program,trial['table'])
            try:
                bad,official=env['eval_program'](env['program_tokenization'](program),trial['table'])
            except (ValueError,TypeError,IndexError):bad,official=1,'n/a'
            official_valid=not bool(bad)
            agree=valid==official_valid and (not valid or answer==official)
            official_match=official_valid and official==trial['gold_execution_answer']
            primary_match=bool(check['execution_match'])
            counts.update(records=1,primary_correct=int(primary_match),official_correct=int(official_match),
                execution_disagreements=int(not agree),credit_disagreements=int(primary_match!=official_match))
            items.append({'run_id':run['run_id'],'item_id':trial['dataset_item_id'],'program':program,
                'primary_valid':valid,'official_valid':official_valid,'primary_answer':answer,
                'official_answer':official if official_valid else None,'execution_agrees':agree,
                'primary_credit':primary_match,'official_credit':official_match})
        summaries.append({'run_id':run['run_id'],**dict(counts)})
    out=root/args.out;out.mkdir(parents=True,exist_ok=True)
    table=out/'finqa-prediction-execution-audit.csv';csvwrite(table,items)
    report={'audited_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'summaries':summaries,
        'official_evaluator_sha256':sha(source),'primary_scorer_sha256':sha(root/'auspicious/finqa.py'),
        'audit_script_sha256':sha(__file__),'input_compressed_records_sha256':inputs,'items_sha256':sha(table),
        'scope':'Literal official tokenization/execution of all 600 predictions; primary bounded-DSL metric unchanged. This is not symbolic program equivalence or full-test leaderboard scoring.'}
    (out/'FINQA_PREDICTION_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
