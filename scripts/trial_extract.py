"""Compare a fixed source panel with the same complete article resolver."""
import argparse
import hashlib
import sys
from pathlib import Path

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['before','after'])
    parser.add_argument('--source',type=Path)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    source=(args.source or root/'src').resolve()
    sys.path.insert(0,str(source))
    from vnbizgraph import storage
    storage.ROOT=root
    from vnbizgraph.collect import load_snapshot
    from vnbizgraph.entities import EntityIndex
    from vnbizgraph.extract import Extractor
    from vnbizgraph.storage import read_json,save_json,write_jsonl
    panel=read_json(root/'data/manifests/coverage-trial.json')
    keys={(p['language'],p['page_id'],p['revision_id']) for p in panel['pages']}
    pages=load_snapshot(root/'data/processed/input_snapshot.json')
    selected=[p for p in pages if (p['language'],p['page_id'],p['revision_id']) in keys]
    assert len(selected)==len(keys)
    print('Indexing',len(pages),'resolver pages for',len(selected),'trial sources',flush=True)
    ex=Extractor(EntityIndex(pages));stats=ex.run(selected,persist=False)
    out=root/'results/coverage_trial'/args.stage
    save_json(out/'metrics.json',stats)
    save_json(out/'source_sha256.json',{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (source/'vnbizgraph').glob('*.py')})
    write_jsonl(out/'edges.jsonl',sorted(ex.edges.values(),key=lambda e:e['id']))
    write_jsonl(out/'evidence.jsonl',ex.evidence.values())
    write_jsonl(out/'nodes.jsonl',[ex.index.entities[k] for k in sorted({e[k] for e in ex.edges.values() for k in ('source','target')})])
    if hasattr(ex,'listing_exclusions'):save_json(out/'listing_exclusions.json',ex.listing_exclusions)
    print('Accepted:',stats['accepted_nodes'],'nodes,',stats['accepted_edges'],'edges;',stats['edges_by_type'],flush=True)

if __name__=='__main__':main()
