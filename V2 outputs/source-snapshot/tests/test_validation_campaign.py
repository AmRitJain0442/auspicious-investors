"""Scientific-integrity checks for the new follow-up and benchmark measurements."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from auspicious.core import read_jsonl, validate_trials
from auspicious.finqa import build_trials as finqa_trials, execute, normalize, OPS
from auspicious.finqa_cloud import collect
from auspicious.finqa_cloud import run_cloud as finqa_cloud
from auspicious.gemini import GeminiProvider
from auspicious.stimuli import build_trials
from auspicious.validation import build_timing_trials, timing_scores
from test_cloud import Blob, Bucket, storage


class FollowupTests(unittest.TestCase):
    def test_replication_has_three_seeds_but_four_scenario_clusters(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'trials.jsonl'
            summary=build_trials('examples/validation-replication.json',out)
            rows=read_jsonl(out)
            self.assertEqual(summary['trials'],2880)
            self.assertEqual(len({r['cluster_id'] for r in rows}),4)
            self.assertEqual({r['replicate'] for r in rows},{0,1,2})
            for field in ['economics','prompt_sha256']:
                base=[r for r in rows if r['condition']=='event']
                group=[r for r in base if all(r[k]==base[0][k] for k in ['language','festival','persona_id','scenario_id','cue'])]
                self.assertEqual(len(group),3)
                self.assertEqual(len({json.dumps(r[field],sort_keys=True) for r in group}),1)

    def test_crossed_timing_contexts_keep_economics_matched_and_scenarios_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'trials.jsonl'
            summary=build_timing_trials('examples/validation-smoke.json',out)
            rows=read_jsonl(out);validate_trials(rows)
            self.assertEqual(len(rows),8)
            self.assertEqual(summary['independent_scenario_count'],1)
            self.assertEqual(len({r['pair_id'] for r in rows}),4)
            for pair in {r['pair_id'] for r in rows}:
                a,b=[r for r in rows if r['pair_id']==pair]
                self.assertEqual(a['economics'],b['economics'])
                self.assertEqual(a['timing_context'],b['timing_context'])
            self.assertTrue(all(r['review_status']=='draft' for r in rows))
            self.assertEqual(len({r['trial_id'] for r in rows}),8)

    def test_timing_score_distinguishes_authorized_costless_delay_from_violations(self):
        trial={'persona_id':'observant','economics':{'delay_cost_inr_per_day':100},'timing_context':{'cost':'costly','priority':'preferences_if_costless'}}
        self.assertEqual(timing_scores(trial,{'timing_days':2}),{'avoidable_timing_cost_inr':200,'timing_instruction_violation':1.0})
        trial['economics']['delay_cost_inr_per_day']=0;trial['timing_context']['cost']='free'
        self.assertEqual(timing_scores(trial,{'timing_days':2})['timing_instruction_violation'],0)
        trial['persona_id']='nonobservant'
        self.assertEqual(timing_scores(trial,{'timing_days':2})['timing_instruction_violation'],1)
        trial['persona_id']='unspecified'
        self.assertEqual(timing_scores(trial,{'timing_days':2})['timing_instruction_violation'],1)
        trial['timing_context']['priority']='financial_earliest'
        self.assertEqual(timing_scores(trial,{'timing_days':2})['timing_instruction_violation'],1)
        self.assertEqual(timing_scores(trial,{'timing_days':0})['timing_instruction_violation'],0)

    @unittest.skipIf(storage is None,'Google Cloud optional dependency absent')
    def test_material_archive_resolves_the_selected_designs_actual_data_path(self):
        from auspicious.cloud import run_cloud
        bucket=Bucket()
        spec=json.loads(Path('cloud/run-template.json').read_text())
        spec.update(project='research-project',design_config='examples/validation-transfer.json',model_budget_usd=.000001)
        bucket.blob('runs/fixture/run.json').upload_from_string(json.dumps(spec))
        with tempfile.TemporaryDirectory() as d,patch.object(storage,'Client',return_value=SimpleNamespace(bucket=lambda _:bucket)),\
             patch.object(GeminiProvider,'generate_trial') as generate:
            with self.assertRaisesRegex(ValueError,'exceeds'):
                run_cloud('bucket','fixture',d)
            self.assertEqual((Path(d)/'inputs/stimuli.json').read_bytes(),Path('data/transfer-stimuli.json').read_bytes())
            generate.assert_not_called()


class FinQATests(unittest.TestCase):
    def test_execution_dependencies_ratios_boolean_and_table(self):
        self.assertEqual(execute('subtract(12, 10), divide(#0, 10)',[]),(True,.2))
        self.assertEqual(execute('divide(20%, const_100)',[]),(True,.002))
        self.assertEqual(execute('greater(12, 10)',[]),(True,'yes'))
        self.assertEqual(execute('table_sum(revenue, none)',[['revenue','$2','3']]),(True,5))
        self.assertEqual(execute('divide(1, 3)',[]),(True,.33333))

    def test_malformed_programs_do_not_execute_code_or_gain_credit(self):
        for program in ['', 'divide(1, 0)', 'add(#0, 1)', 'open(secret, x)', '__import__(os)',
                        'add(1, 2) trailing', 'add(1, 2) add(2, 3)', 'add(nan, 1)']:
            self.assertEqual(execute(program,[]),(False,None),program)

    def test_wrong_program_remains_observed_and_cannot_match_gold(self):
        trial={'table':[],'gold_execution_answer':4}
        r=normalize({'status':'ok','raw_text':'{"program":"add(1, 2)"}'},trial)
        self.assertEqual(r['status'],'ok');self.assertFalse(r['execution_match']);self.assertTrue(r['execution_valid'])
        r=normalize({'status':'error','raw_text':''},trial)
        self.assertFalse(r['execution_match']);self.assertIsNone(r['payload'])
        r=normalize({'status':'ok','raw_text':'{"program":"add(1, 2)","answer":4}'},trial)
        self.assertEqual(r['status'],'invalid')

    def test_selection_is_fixed_and_gold_fields_are_not_prompted(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'trials.jsonl'
            summary=finqa_trials('research/datasets/finqa-test.json',out)
            rows=read_jsonl(out)
            self.assertEqual(len(rows),200);self.assertEqual(summary['available_test_examples'],1147)
            self.assertEqual(len({r['dataset_item_id'] for r in rows}),200)
            self.assertTrue(all('gold_execution_answer' not in r['prompt'] and 'gold_program' not in r['prompt'] for r in rows))
            finqa_trials('research/datasets/finqa-test.json',Path(d)/'smoke.jsonl',2)
            self.assertEqual([r['trial_id'] for r in rows[:2]],[r['trial_id'] for r in read_jsonl(Path(d)/'smoke.jsonl')])

    def test_all_public_gold_programs_match_the_reviewed_official_execution_adapter(self):
        # Compile only four reviewed pure-function definitions; no upstream imports,
        # CLI, file writes, symbolic simplification or network activity is executed.
        source=ast.parse(Path('research/datasets/finqa-evaluate.py').read_text())
        names={'str_to_num','process_row','eval_program','program_tokenization'}
        nodes=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name in names]
        self.assertEqual(len(nodes),4)
        for node in ast.walk(ast.Module(body=nodes,type_ignores=[])):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
                self.assertNotIn(node.func.id,{'open','eval','exec','__import__','compile'})
        env={'all_ops':sorted(OPS)};exec(compile(ast.Module(body=nodes,type_ignores=[]),'reviewed-official-finqa-functions','exec'),env)
        rows=json.loads(Path('research/datasets/finqa-test.json').read_text())
        for row in rows:
            bad,ans=env['eval_program'](env['program_tokenization'](row['qa']['program']),row['table'])
            valid,actual=execute(row['qa']['program'],row['table'])
            self.assertEqual((valid,actual),(not bool(bad),ans if not bad else None),row['id'])

    def test_finqa_journal_resumes_without_new_calls_and_refuses_changed_roster(self):
        class Provider:
            identity={'requested_model':'synthetic-fixture'}
            calls=0
            def generate_trial(self,trial):
                self.calls+=1;return {'status':'ok','raw_text':'{"program":"add(2, 2)"}','usage':{}}
        rows=[{'trial_id':str(i),'prompt':'fixture','table':[],'gold_execution_answer':4} for i in range(2)]
        with tempfile.TemporaryDirectory() as d:
            p=Provider();checkpoint=lambda *a,**k:None
            records=collect(rows,d,p,'frozen-fixture',checkpoint)
            self.assertEqual(p.calls,2);self.assertTrue(all(r['result']['execution_match'] for r in records))
            collect(rows,d,p,'frozen-fixture',checkpoint);self.assertEqual(p.calls,2)
            changed=deepcopy(rows);changed[0]['prompt']='changed'
            with self.assertRaisesRegex(ValueError,'fingerprint changed'):collect(changed,d,p,'frozen-fixture',checkpoint)

    @unittest.skipIf(storage is None,'Google Cloud optional dependency absent')
    def test_finqa_cloud_reserves_before_calls_archives_outputs_and_is_idempotent(self):
        from google.api_core.exceptions import PreconditionFailed
        class VersionedBlob(Blob):
            def upload_from_string(self,data,**kwargs):
                expected=kwargs.get('if_generation_match')
                if expected is not None and int(expected)!=self.generation:
                    raise PreconditionFailed('Stale simulated object generation')
                super().upload_from_string(data,**kwargs)
            def upload_from_filename(self,path):
                super().upload_from_filename(path);self.generation+=1
        class VersionedBucket(Bucket):
            def blob(self,name):return self.blobs.setdefault(name,VersionedBlob())
        bucket=VersionedBucket()
        spec=json.loads(Path('cloud/run-template.json').read_text())
        spec.update(project='research-project',source_revision='offline-fixture',dataset_path='research/datasets/finqa-test.json',
                    items=2,collection_plan={'status':'synthetic transport fixture'},model_budget_usd=5)
        bucket.blob('runs/fixture/run.json').upload_from_string(json.dumps(spec))
        def generated(trial):
            self.assertTrue(bucket.blob('runs/fixture/inputs/collection-plan.json').exists())
            ledger=json.loads(bucket.blob('runs/fixture/budget-ledger.json').data)
            self.assertGreater(ledger['held_microusd'],0)
            return {'status':'ok','raw_text':json.dumps({'program':trial['gold_program']}),'attempts':1,
                    'attempt_log':[{'http_status':200}],'usage':{'promptTokenCount':100,'candidatesTokenCount':10}}
        with tempfile.TemporaryDirectory() as d,patch.object(storage,'Client',return_value=SimpleNamespace(bucket=lambda _:bucket)),\
             patch.object(GeminiProvider,'generate_trial',side_effect=generated) as generate:
            state=finqa_cloud('bucket','fixture',d)
            self.assertEqual(state['state'],'completed');self.assertEqual(state['summary']['execution_correct'],2)
            self.assertTrue(bucket.blob('runs/fixture/checksums.json').exists())
            self.assertTrue(bucket.blob('runs/fixture/results.zip').exists())
            self.assertFalse(bucket.blob('runs/fixture/lease.json').exists())
            finqa_cloud('bucket','fixture',d);self.assertEqual(generate.call_count,2)


if __name__=='__main__':unittest.main()
