"""Compare an exact-revision replay, including a different Python hash seed.

This mutates processed outputs by running the normal extractor again. Use after
freezing code/development manifests and before downstream audit/import/package.
"""
import hashlib
import json
import os
import subprocess
import sys
from vnbizgraph.storage import ROOT,now,read_json,read_jsonl,save_json

def normalized(value):
    if isinstance(value,dict):return {k:normalized(v) for k,v in sorted(value.items())}
    if isinstance(value,list):
        values=[normalized(v) for v in value]
        return sorted(values,key=lambda v:json.dumps(v,ensure_ascii=False,sort_keys=True))
    return value

def signatures():
    result={}
    for name in ('nodes','edges','evidence','candidates','page_survey'):
        rows=read_jsonl(ROOT/f'data/processed/{name}.jsonl')
        content=json.dumps(normalized(rows),ensure_ascii=False,sort_keys=True,separators=(',',':'))
        result[name]={'rows':len(rows),'semantic_sha256':hashlib.sha256(content.encode('utf-8')).hexdigest()}
    metrics=read_json(ROOT/'results/metrics.json');metrics.pop('generated_at',None)
    result['metrics']=metrics
    return result

def main():
    before=signatures();started=now()
    save_json(ROOT/'results/replay_before.json',before)
    env=dict(os.environ,PYTHONHASHSEED='1967',PYTHONUNBUFFERED='1')
    subprocess.run([sys.executable,'scripts/finalize_dataset.py','--snapshot','data/processed/input_snapshot.json'],cwd=ROOT,env=env,check=True)
    after=signatures()
    differences=[k for k in before if before[k]!=after[k]]
    result={'started_at':started,'completed_at':now(),'passed':not differences,
            'procedure':'Same source and exact Wikipedia revisions; second process PYTHONHASHSEED=1967; compare records with collection ordering normalized',
            'before':before,'after':after,'differences':differences,
            'limits':'Verified on this Windows host; an independent second-machine replay is not claimed.'}
    save_json(ROOT/'results/replay_verification.json',result)
    print('Replay comparison:', 'PASS' if not differences else differences,flush=True)
    if differences:raise SystemExit(1)

if __name__=='__main__':main()
