"""Freeze a consistent pilot comparison and full output from one loaded corpus."""
from vnbizgraph.collect import load_pages
from vnbizgraph.entities import EntityIndex
from vnbizgraph.extract import Extractor
from vnbizgraph.storage import ROOT, read_json, save_json
import json
import copy
import argparse
import hashlib

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--snapshot');args=parser.parse_args()
    if args.snapshot:
        records=read_json(ROOT/args.snapshot)['pages']
        pages=[read_json(ROOT/'data/raw_revisions'/p['language']/f'{p["page_id"]}-{p["revision_id"]}.json') for p in records]
        if any(p is None for p in pages):raise ValueError('Snapshot revision missing')
    else:pages=load_pages()
    def code_hashes():return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'src/vnbizgraph').glob('*.py')}
    source_hashes=code_hashes()
    print(f'Indexing {len(pages)} cached pages',flush=True)
    index=EntityIndex(pages)
    pilot=set(read_json(ROOT/'data/manifests/pilot-pages.json'))
    selected=[p for p in pages if f'{p["language"]}:{p["page_id"]}' in pilot]
    result=Extractor(copy.deepcopy(index)).run(selected,persist=False);result['resolver_pages']=len(pages)
    save_json(ROOT/'results/pilot_resolved_metrics.json',result)
    print(f'Pilot: {result["accepted_nodes"]} nodes, {result["accepted_edges"]} edges',flush=True)
    result=Extractor(index).run(pages);result['resolver_pages']=len(pages)
    save_json(ROOT/'results/metrics.json',result)
    unchanged=source_hashes==code_hashes()
    save_json(ROOT/'results/extraction_run.json',{'source_sha256':source_hashes,'source_unchanged_during_run':unchanged,'pages':len(pages),'input_snapshot':'data/processed/input_snapshot.json'})
    if not unchanged:raise RuntimeError('Source changed during extraction; rerun before treating this output as a stable checkpoint')
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__': main()
