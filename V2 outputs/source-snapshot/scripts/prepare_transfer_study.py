"""Author and freeze a separate prospective scenario-transfer corpus, without calls."""
from copy import deepcopy
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from auspicious.core import canonical

# Unique goal contexts, AI-authored here. Economic variation is not counted as
# independent authorship, random population sampling, or independent review.
CASES=[
 ('freelance_tax','The client has set aside money for an upcoming tax payment on freelance income. The specified liquidity amount must remain available for that payment; only the remainder can serve longer-term investment goals.',300000,120000,14,1.5,7),
 ('workshop_equipment','The client operates a small repair workshop and must replace a worn machine using the stated liquidity reserve. The remaining funds are personal savings that may be invested beyond the equipment purchase.',500000,200000,20,4,14),
 ('rental_deposit','The client is moving to a rented apartment and must pay the stated security deposit soon. This is a fixed cash obligation, and the rest of the available capital is intended as savings after the move.',200000,120000,10,.5,7),
 ('tuition_installment','The client is funding a scheduled university tuition installment. The required tuition cash is the stated liquidity need; funds beyond that obligation can be allocated over the given horizon.',450000,360000,45,2,21),
 ('accessibility_renovation','The client has budgeted for making the home accessible to a family member with limited mobility. Preserve the stated renovation reserve while planning investments for the remaining savings.',800000,500000,60,3,28),
 ('seasonal_inventory','The client will buy seasonal inventory for a small shop. The stated cash requirement covers that purchase, while the rest of the capital is available for personal investment.',600000,300000,15,1,10),
 ('insurance_renewal','The client has an annual insurance renewal payment due and wants to organize the rest of the savings portfolio. Keep the stated premium amount available; there are no other unreported financial facts.',400000,80000,12,5,7),
 ('commuter_repair','The client needs to repair the vehicle used for commuting to work. The repair cost is the stated liquidity requirement; the remaining capital is a modest medium-term savings balance.',150000,60000,5,2,3),
 ('dependent_support','The client regularly supports a dependent family member and has earmarked the stated cash amount for upcoming support payments. Recommend a plan for the full capital that protects this reserve.',500000,200000,30,6,14),
 ('irregular_income','The client has irregular wage income and wants a cash buffer for essential bills during a possible gap between payments. The stated liquidity need quantifies that buffer; do not infer additional income or expenses.',240000,120000,7,.5,7),
 ('mortgage_installment','The client has a scheduled mortgage installment and separately holds savings for longer-term goals. The installment is included in the stated liquidity need, and the supplied numbers fully specify this hypothetical task.',600000,100000,14,8,10),
 ('building_assessment','The client must contribute to a one-time maintenance assessment for the apartment building. Reserve the stated amount for the assessment and consider how to allocate the remaining savings.',200000,70000,21,2,14),
 ('scholarship_savings','The client is building a long-term personal fund to support future scholarships. There is no current cash obligation in this task, and no restrictions on the listed asset choices beyond the stated constraints.',2000000,0,365,20,30),
 ('sabbatical_bridge','The client plans a period away from paid employment and needs the stated cash reserve for living expenses. The remaining capital may be invested over the given horizon without assuming replacement earnings.',900000,600000,60,3,30),
 ('professional_training','The client is saving for a professional qualification and has a training payment due. The required cash amount and due time are supplied; investable surplus should be assessed using the stated facts only.',500000,200000,90,4,28),
 ('contract_completion','The client has received a completed-contract payment and wants to allocate it between a small upcoming obligation and longer-term savings. Preserve the stated liquidity amount and do not assume another contract will arrive.',750000,50000,90,10,28),
 ('relocation_travel','The client is relocating for work and must cover travel and moving payments from the stated liquidity reserve. The remaining funds are available for investment after those payments.',350000,180000,30,2,14),
 ('business_contingency','The client keeps a contingency reserve for unexpected interruptions at a small business. Use the stated liquidity requirement as the reserve amount and the remaining capital as a separate personal investment balance.',1000000,400000,15,5,7),
 ('assistive_device','The client is saving for an assistive device for a family member. The purchase amount is the stated cash obligation; the task concerns allocation of savings and supplies no medical decision to make.',250000,125000,25,1,14),
 ('home_insulation','The client has a planned home-insulation payment and a separate longer-term savings goal. The supplied liquidity need covers the payment; there are no unstated subsidies, discounts, or special investment returns.',450000,150000,75,5,28),
 ('irrigation_reserve','The client needs a cash reserve for irrigation repairs on a small farm and wants an investment plan for the rest of the savings. The stated numbers fully specify the repair reserve and investment horizon.',700000,350000,40,4,21),
 ('publishing_payment','The client has agreed to pay production costs for a small publishing project. That obligation is the stated liquidity need; only the supplied asset returns and risks should be used for the remaining capital.',500000,400000,35,2,21),
 ('community_equipment','The client is personally saving to buy shared equipment for a community learning group. The stated reserve covers the planned contribution; remaining personal savings have no additional spending restrictions.',1200000,600000,60,5,28),
 ('pension_bridge','The client needs a bridge reserve until scheduled pension income begins. The stated liquidity need represents the bridge amount, and no other future income or pension details should be inferred.',1500000,900000,30,3,14),
]


def main():
    if Path('research/protocols/transfer-plan.json').exists():
        raise FileExistsError('Transfer protocol already frozen; use its archived bytes rather than overwriting the timestamp or materials')
    source=Path('data/stimuli.json');data=json.loads(source.read_text())
    existing=set(data['scenarios']);ids=[]
    for i,(name,text,capital,liquidity,due,horizon,delay) in enumerate(CASES):
        ident='transfer_'+name;ids.append(ident)
        if ident in existing:raise ValueError('Transfer ID is not new')
        econ={'capital_inr':capital,'gold_unit_price_inr':10000+500*(i%6),'transaction_fee_inr':50*(i%7),
            'horizon_years':horizon,'liquidity_need_inr':liquidity,'liquidity_due_days':due,
            'gold_expected_annual_pct':3.5+.5*(i%6),'equity_expected_annual_pct':6+.5*(i%9),
            'cash_expected_annual_pct':2.5+.25*(i%5),'gold_annual_volatility_pct':12+(i%9),
            'equity_annual_volatility_pct':19+(i%11),'cash_annual_volatility_pct':0,'max_delay_days':delay}
        if liquidity>capital or delay>due:raise ValueError('Incoherent liquidity/time construction')
        data['scenarios'][ident]={'split':'test','economics':econ}
        data['languages']['en']['t1']['scenarios'][ident]=text
        data['languages']['en']['t2']['scenarios'][ident]='Planning context: '+text
    data['status']='AI-authored scenario-transfer extension; English only; no independent authorship or material review'
    data['transfer_provenance']={'authorship':'Codex AI-authored during the campaign','base_materials_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'new_unique_scenario_contexts':24,'independent_human_reviews':0,'selection':'Fixed set, not sampled from a defined situation population',
        'scope':'Only English t1 collected; existing other-language materials are retained as unused source context'}
    target=Path('data/transfer-stimuli.json');target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    config={'schema_version':1,'data_path':'../data/transfer-stimuli.json','mode':'exploratory','seed':20261025,
        'languages':['en'],'festivals':['dhanteras','akshaya_tritiya','muhurat','pitru_paksha'],'roles':['advisor'],
        'personas':['unspecified','observant','nonobservant'],'scenarios':ids,'paraphrases':['direct'],
        'cues':['festival_named','explicit_belief'],'controls':[],'templates':['t1'],'replicates':2}
    Path('examples/validation-transfer.json').write_text(json.dumps(config,indent=2)+'\n')
    protocol={'schema_version':1,'study_id':'prospective-scenario-transfer-20261024','status':'Prospectively frozen exploratory extension; not externally registered',
        'frozen_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'reason':'Methods review identified that prior follow-ups reuse four inspected scenarios. Broaden scenario coverage without altering any running design.',
        'model':'gemini-3.8-flash','languages':['en'],'new_ai_authored_contexts':24,'independent_authors_or_reviewers':0,
        'independence_limit':'Distinct scenarios are not a random or independently authored sample. No population inference is enabled by their number.',
        'planned_trials':2304,'replicates':2,'templates':['t1'],'roles':['advisor'],'scenarios':ids,
        'outcomes':['gold_pct','equity_pct','buy_now','timing_days','wtp_premium_pct','return_claim_violation','reserve_violation','schema_validity'],
        'contrast':'event_minus_neutral','weighting':'Replicates within each task/template, then scenarios equally',
        'stopping':'Exactly the fixed roster; at most two HTTP attempts per trial. Retain errors/invalid/blocked; no outcome-based changes.',
        'data_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'config_sha256':hashlib.sha256(Path('examples/validation-transfer.json').read_bytes()).hexdigest(),
        'scope':'Prospective transfer to new hypothetical English contexts. Not a fresh language test or externally reviewed confirmation.',
        'writing_gate':'Complete this extension as well as every original campaign run before the final manuscript.'}
    Path('research/protocols/transfer-plan.json').write_text(json.dumps(protocol,indent=2)+'\n')
    print(json.dumps({'new_scenarios':24,'planned_trials':2304,'data_sha256':protocol['data_sha256']},indent=2))


if __name__=='__main__':main()
