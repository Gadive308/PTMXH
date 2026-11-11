"""Freeze a consistent pilot comparison and full output from one loaded corpus."""
from vnbizgraph.collect import load_pages,load_snapshot
from vnbizgraph.entities import EntityIndex,classify
from vnbizgraph.extract import Extractor
from vnbizgraph.storage import ROOT, read_json, save_json
import json
import copy
import argparse
import hashlib

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--snapshot');parser.add_argument('--historical',action='store_true');args=parser.parse_args()
    print('Loading cached Wikipedia revisions',flush=True)
    if args.snapshot:
        pages=load_snapshot(ROOT/args.snapshot)
    else:pages=load_pages()
    def code_hashes():return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'src/vnbizgraph').glob('*.py')}
    source_hashes=code_hashes()
    print(f'Indexing {len(pages)} cached pages',flush=True)
    index=EntityIndex(pages)
    history=load_snapshot(ROOT/args.snapshot,'historical') if args.snapshot else []
    if args.historical:
        latest={(p['language'],p['page_id']):p for p in pages}
        records=[r for filename in ('historical-development.json','historical-expanded.json','historical-people.json','historical-lists.json','historical-peer.json','historical-earlier.json')
                 for r in read_json(ROOT/'data/manifests'/filename,{}).get('records',{}).values()]
        editions={(r['language'],r['page_id'],r['revision_id']):r for r in records}
        history=[]
        for (lang,pid,rid),r in sorted(editions.items()):
            current=latest.get((lang,pid))
            if not current or current['revision_id']==rid or current['title']!=r['title']:continue
            eligible_list=current['title'].casefold().startswith(('list of ','danh sách ')) and any(country in current['title'].casefold() for country in ('vietnam','việt nam'))
            if index.types[lang,pid] not in ('Organization','Person') and not eligible_list:continue
            page=read_json(ROOT/f'data/raw_revisions/{lang}/{pid}-{rid}.json')
            if hashlib.sha256(page['wikitext'].encode()).hexdigest()!=r['sha256']:raise ValueError('Historical revision content mismatch')
            if classify(page)==index.types[lang,pid]:history.append(page)
    for p in history:p['historical_observation']=True
    pilot=set(read_json(ROOT/'data/manifests/pilot-pages.json'))
    selected=[p for p in pages if f'{p["language"]}:{p["page_id"]}' in pilot]
    result=Extractor(copy.deepcopy(index)).run(selected,persist=False);result['resolver_pages']=len(pages)
    save_json(ROOT/'results/pilot_resolved_metrics.json',result)
    print(f'Pilot: {result["accepted_nodes"]} nodes, {result["accepted_edges"]} edges',flush=True)
    result=Extractor(index).run(pages+history);result['resolver_pages']=len(pages)
    save_json(ROOT/'results/metrics.json',result)
    unchanged=source_hashes==code_hashes()
    save_json(ROOT/'results/extraction_run.json',{'source_sha256':source_hashes,'source_unchanged_during_run':unchanged,'pages':len(pages),'input_snapshot':'data/processed/input_snapshot.json'})
    if not unchanged:raise RuntimeError('Source changed during extraction; rerun before treating this output as a stable checkpoint')
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__': main()
