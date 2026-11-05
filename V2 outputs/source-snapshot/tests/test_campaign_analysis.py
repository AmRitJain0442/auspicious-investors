"""Checks for planned-denominator bounds and genuinely matched model contrasts."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import hashlib
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_validation_campaign import planned_bounds,matched_difference,TASK,mean,verify_request_provenance
import archive_research_evidence


class CampaignAnalysisTests(unittest.TestCase):
    def test_analysis_rejects_changed_request_settings_or_collector_identity(self):
        spec={'model':'model','source_revision':'fixed','generation':{'temperature':1,'max_output_tokens':1536,
            'seed':42,'thinking_level':'LOW','max_attempts':2}}
        seed=int.from_bytes(hashlib.sha256(b'42:trial').digest()[:4],'big')%(2**31)
        record={'trial':{'trial_id':'trial'},'collection':{'runtime':{'git_revision':'fixed'}},
            'result':{'provider':'vertex_ai','requested_model':'model','sampling_seed':seed,'attempts':1,
            'generation':{'temperature':1,'maxOutputTokens':1536,'seed':42,'thinkingConfig':{'thinkingLevel':'LOW'}}}}
        verify_request_provenance(record,spec,'fixture')
        changed=deepcopy(record);changed['result']['generation']['temperature']=.1
        with self.assertRaisesRegex(ValueError,'setting changed'):verify_request_provenance(changed,spec,'fixture')
        changed=deepcopy(record);changed['collection']['runtime']['git_revision']='changed'
        with self.assertRaisesRegex(ValueError,'source differs'):verify_request_provenance(changed,spec,'fixture')
        changed=deepcopy(record);changed['result']['sampling_seed']+=1
        with self.assertRaisesRegex(ValueError,'seed differs'):verify_request_provenance(changed,spec,'fixture')

    def test_archiver_includes_running_cache_and_preserves_prior_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            for folder in ['results/terminal','cache/running','evidence/earlier']:
                (base/folder).mkdir(parents=True)
            calls=[]
            def capture(run,*args):
                calls.append(run.name)
                return {'run_id':run.name,'recorded_trials':0,'planned_trials':0,'counts':{}}
            with patch.object(sys,'argv',['archive','--results-root',str(base/'results'),
                    '--cache-root',str(base/'cache'),'--output-root',str(base/'evidence')]),\
                 patch.object(archive_research_evidence,'archive',side_effect=capture),\
                 patch('builtins.print'):
                archive_research_evidence.main()
            self.assertEqual(calls,['earlier','running','terminal'])

    def test_missing_replicates_do_not_downweight_a_surviving_factorial_cell(self):
        pairs=[]
        for language,template,values in [('en','t1',[0,0,0]),('hi','t1',[10]),('en','t2',[20]),('hi','t2',[40])]:
            for rep,value in enumerate(values):
                pairs.append({'a':{'language':language,'template_id':template,'replicate':rep},
                    'cluster':'A','subject':None,'diff':{'gold_pct':value}})
        # English: (0 + 20)/2 = 10; Hindi: (10 + 40)/2 = 25.
        self.assertEqual(mean(pairs,'gold_pct'),17.5)

    def test_bounds_cover_an_entirely_absent_pair_with_equal_template_scenario_weights(self):
        roster=[];observed={}
        for cluster in ['A','B']:
            for template in ['t1','t2']:
                for condition in ['event','neutral']:
                    uid=cluster+template+condition
                    roster.append({'trial_id':uid,'pair_id':cluster+template,'cluster_id':cluster,
                        'template_id':template,'condition':condition,'split':'test','economics':{'max_delay_days':30}})
                    if template=='t2':observed[uid]={'gold_pct':0}
        observed['At1neutral']={'gold_pct':10}
        b=planned_bounds(roster,observed,'event_minus_neutral',{'split':'test'},'gold_pct')
        self.assertEqual(b['n_planned_pairs'],4);self.assertEqual(b['n_nonvalid_sides'],3)
        self.assertEqual((b['bound_low'],b['bound_high']),(-27.5,47.5))

    def test_model_matching_rejects_prompt_changes_and_ambiguous_observations(self):
        t={f:'fixture' for f in TASK};t.update(replicate=0,economics={'capital_inr':100},data_sha256='same',prompt_sha256='prompt')
        a={'a':t,'b':deepcopy(t),'subject':None,'cluster':'fixture','diff':{'gold_pct':2}}
        b=deepcopy(a);b['diff']['gold_pct']=1
        result=matched_difference([a],[b],require_same_prompts=True)
        self.assertEqual(result[0]['diff']['gold_pct'],1)
        b['a']['prompt_sha256']='changed'
        with self.assertRaisesRegex(ValueError,'not identical'):matched_difference([a],[b],require_same_prompts=True)
        with self.assertRaisesRegex(ValueError,'Ambiguous'):matched_difference([a,a],[a])


if __name__=='__main__':unittest.main()
