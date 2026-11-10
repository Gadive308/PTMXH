"""Freeze reviewable local milestones without recopying the cached corpus."""
import argparse
import shutil
import hashlib
from vnbizgraph.storage import ROOT,now,read_json,save_json

def main():
    parser=argparse.ArgumentParser();parser.add_argument('name');parser.add_argument('--note',default='');args=parser.parse_args()
    if not args.name.replace('-','').replace('_','').isalnum():raise ValueError('Simple checkpoint name required')
    out=ROOT/'checkpoints'/args.name
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True)
    for directory in ('src','scripts','tests','data/processed','data/evaluation'):
        shutil.copytree(ROOT/directory,out/directory,ignore=shutil.ignore_patterns('__pycache__','*.egg-info','*labels*.csv'))
    for filename in ('metrics.json','data_audit.json','precision.json','tests.xml','coverage_funnel.json'):
        source=ROOT/'results'/filename
        if source.exists():
            (out/'results').mkdir(exist_ok=True);shutil.copy2(source,out/'results'/filename)
    source_hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'src').rglob('*.py')}
    manifest={'created_at':now(),'note':args.note,'metrics':read_json(ROOT/'results/metrics.json'),'source_sha256':source_hashes,
              'raw_corpus':'data/raw and data/raw_revisions in project; initial raw corpus also frozen in checkpoints/20261110-1502/wikipedia-data.zip',
              'precision':'chưa xác nhận Precision độc lập','neo4j':'Checkpoint is extraction data; database refresh is separately verified.'}
    save_json(out/'manifest.json',manifest)
    print(out)

if __name__=='__main__':main()
