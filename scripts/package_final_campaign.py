"""Package a completed, reviewed computational campaign and verify every ZIP member.

No model calls, cloud writes, Git mutations, or paper authoring occur here.
Collector source archives and the tracked-file list are supplied by native Git.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path,PurePosixPath
import sys
import zipfile

from analyze_validation_campaign import progress,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tracked-files',required=True);p.add_argument('--collector-archives',required=True)
    p.add_argument('--output',required=True);p.add_argument('--source-revision',required=True)
    p.add_argument('--edition',default='completed-computational-study')
    a=p.parse_args();repo=Path(__file__).resolve().parents[1];dest=Path(a.output).resolve()
    if dest.exists():raise ValueError('Refusing to overwrite an existing final delivery archive')
    campaign=json.loads((repo/'research/campaign.json').read_text())
    if not all(r['ready'] for r in progress(campaign,repo/'research/evidence')):
        raise ValueError('Not all planned terminal datasets have verified complete archives')
    analysis=repo/'research/tables/final/ANALYSIS_MANIFEST.json'
    manifest=json.loads(analysis.read_text())
    if not manifest.get('all_planned_rosters_accounted_for'):raise ValueError('Incomplete analysis')
    for name,want in manifest['tables'].items():
        if sha(analysis.parent/name)!=want:raise ValueError('Changed final table: '+name)
    figures=repo/'research/figures/final/FIGURE_MANIFEST.json'
    if not figures.exists():raise ValueError('No completed figure manifest')
    papers=repo/'research/paper'
    required=['Mahurat_Paper.pdf','paper.tex','Research_Quality_Report.pdf','Research_Quality_Report.md',
              'QUALITY_RATINGS.json','FINAL_VALIDATION.json']
    for name in required:
        if not (papers/name).is_file():raise ValueError('Missing reviewed paper artifact: '+name)
    validation=json.loads((papers/'FINAL_VALIDATION.json').read_text())
    if not validation.get('passed'):raise ValueError('Final document/data validation has not passed')
    if validation.get('analysis_manifest_sha256')!=sha(analysis):raise ValueError('Document validation refers to another analysis')
    for name,want in validation['artifact_hashes'].items():
        if sha(repo/name)!=want:raise ValueError('Reviewed artifact changed: '+name)
    members={}
    tracked=Path(a.tracked_files).read_text(encoding='utf-8-sig').splitlines()
    for filename in tracked:
        rel=PurePosixPath(filename)
        if rel.is_absolute() or '..' in rel.parts or any(t.startswith(('.records-','.gzip-','.env')) for t in rel.parts):
            raise ValueError('Unsafe or temporary tracked file: '+filename)
        source=(repo/filename).resolve()
        if not source.is_relative_to(repo) or not source.is_file():raise ValueError('Tracked source missing or outside repository')
        members['repository/'+rel.as_posix()]=source
    collectors=Path(a.collector_archives)
    sources=json.loads((collectors/'COLLECTOR_SOURCES.json').read_text(encoding='utf-8-sig'))
    for entry in sources['archives']:
        source=collectors/entry['filename']
        if sha(source)!=entry['sha256']:raise ValueError('Changed collector source archive')
        members['collector_sources/'+source.name]=source
    members['collector_sources/COLLECTOR_SOURCES.json']=collectors/'COLLECTOR_SOURCES.json'
    for name in ['Mahurat_Paper.pdf','Research_Quality_Report.pdf']:
        members[name]=papers/name
    members['Research_Figures.pdf']=repo/'research/figures/final/Research_Figures.pdf'
    readme=(repo/'research/reproducibility/FINAL_DELIVERY_README.md').read_bytes()
    quality_markdown=(papers/'Research_Quality_Report.md').read_text()
    quality_markdown=quality_markdown.replace('(../','(repository/research/').replace('(generated/','(repository/research/paper/generated/')
    generated={'READ_ME_FIRST.md':readme,'Research_Quality_Report.md':quality_markdown.encode()}
    for suffix in ['pdf','svg','png']:
        graphic=repo/'research/figures/diagrams'/('00_graphical_abstract.'+suffix)
        if graphic.exists():members['Graphical_Abstract.'+suffix]=graphic
    metadata={'packaged_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
        'source_revision':a.source_revision,'campaign_id':campaign['campaign_id'],'edition':a.edition,
        'planned_observations_across_scientific_datasets':2400+28800+campaign['follow_up_planned_trials'],
        'observation_key':['run_id','trial_id'],'all_planned_terminal_archives_verified':True,
        'analysis_manifest_sha256':sha(analysis),'document_validation_sha256':sha(papers/'FINAL_VALIDATION.json'),
        'scope':'Completed computational protocol with retained errors/invalid outputs; anonymous manuscript; private delivery, no independent review or public release implied.'}
    generated['PACKAGING.json']=(json.dumps(metadata,indent=2)+'\n').encode()
    hashes={name:sha(path) for name,path in sorted(members.items())}
    hashes.update({name:hashlib.sha256(raw).hexdigest() for name,raw in generated.items()})
    generated['SHA256SUMS.json']=(json.dumps(hashes,indent=2)+'\n').encode()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
        for name,path in sorted(members.items()):z.write(path,name)
        for name,raw in sorted(generated.items()):z.writestr(name,raw)
    with zipfile.ZipFile(dest) as z:
        if len(z.namelist())!=len(set(z.namelist())):raise ValueError('Duplicate ZIP names')
        if z.testzip() is not None:raise ValueError('ZIP CRC verification failed')
        for name,want in hashes.items():
            h=hashlib.sha256()
            with z.open(name) as source:
                for chunk in iter(lambda:source.read(4*1024*1024),b''):h.update(chunk)
            if h.hexdigest()!=want:raise ValueError('ZIP SHA256 mismatch: '+name)
    report={'archive':dest.name,'bytes':dest.stat().st_size,'sha256':sha(dest),
        'zip_members':len(hashes)+1,'individually_sha256_verified_members':len(hashes),
        'manifest_self_hash_excluded':True,**metadata}
    dest.with_suffix('.verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
