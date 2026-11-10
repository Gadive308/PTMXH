import hashlib
import json
import platform
import subprocess
import zipfile
from pathlib import Path
from vnbizgraph.storage import ROOT, now, read_json, read_jsonl, save_json, digest

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def main():
    metrics=read_json(ROOT/'results/metrics.json')
    database=read_json(ROOT/'results/neo4j_verification.json')
    analysis=read_json(ROOT/'results/network_analysis.json')
    audit=read_json(ROOT/'results/data_audit.json')
    extraction=read_json(ROOT/'results/extraction_run.json')
    replay=read_json(ROOT/'results/replay_verification.json',{})
    import xml.etree.ElementTree as ET
    suites=ET.parse(ROOT/'results/tests.xml').getroot().iter('testsuite')
    assert all(int(s.attrib.get('failures',0))==int(s.attrib.get('errors',0))==0 for s in suites), 'Tests must pass before release'
    assert audit.get('passed') is True, 'Audit must pass before release'
    assert replay.get('passed') is True, 'Exact-input replay verification must pass before release'
    assert replay['after']['metrics']['accepted_nodes']==metrics['accepted_nodes'] and replay['after']['metrics']['accepted_edges']==metrics['accepted_edges'], 'Replay verification belongs to a different dataset'
    assert extraction.get('source_unchanged_during_run') is True, 'Extraction source changed during run'
    assert extraction['source_sha256']=={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'src/vnbizgraph').glob('*.py')}, 'Rerun extraction after source changes'
    expected=(metrics['accepted_nodes'],metrics['accepted_edges'])
    records=[read_jsonl(ROOT/f'data/processed/{name}.jsonl') for name in ('nodes','edges','evidence')]
    fingerprint=digest(json.dumps(records,sort_keys=True,ensure_ascii=False))
    assert database['snapshot']==fingerprint, 'Neo4j verification belongs to different data'
    assert analysis['snapshot']==fingerprint, 'Analysis belongs to different data'
    assert expected==(database['second_import']['nodes'],database['second_import']['edges'])
    assert expected==(analysis['nodes'],analysis['edges'])==(audit['nodes'],audit['edges'])
    out=ROOT/'release';out.mkdir(exist_ok=True)
    source=[]
    for directory in ('src','scripts','tests','queries','docs','results'):
        source.extend(p for p in (ROOT/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts and not any(s.endswith('.egg-info') for s in p.parts) and p.suffix!='.pyc')
    source.extend(ROOT/name for name in ('.gitignore','.gitattributes','.env.example','README.md','LICENSE','DATA_LICENSE.md','requirements.txt','requirements.lock.txt','pyproject.toml') if (ROOT/name).exists())
    data=[p for p in (ROOT/'data').rglob('*') if p.is_file() and 'labels' not in p.name and not p.name.endswith('.tmp')]+[ROOT/'DATA_LICENSE.md']
    records=[]
    for name,paths in [('source-and-results.zip',source),('wikipedia-data.zip',data)]:
        target=out/name
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in sorted(paths): z.write(p,p.relative_to(ROOT).as_posix())
        records.append({'file':name,'bytes':target.stat().st_size,'sha256':sha(target),'members':len(paths)})
    manifest={'created_at':now(),'python':platform.python_version(),'platform':platform.platform(),
              'files':records,'source_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in source if p.suffix in ('.py','.toml')},
              'metrics':metrics,'neo4j':database,'replay_verified':True,
              'precision':'chưa xác nhận Precision độc lập','llm_in_extraction_pipeline':False,
              'development_review':'assistant preliminary inspection; not independent human annotation',
              'raw_replay':'Unzip wikipedia-data.zip into the project before running extractor; exact article revisions are cached.'}
    save_json(out/'manifest.json',manifest)
    print(json.dumps(records,indent=2))

if __name__=='__main__': main()
