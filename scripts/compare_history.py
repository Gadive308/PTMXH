"""Measure dated corporate disclosures against the current accepted graph."""
from collections import Counter
from vnbizgraph.storage import ROOT,read_json,read_jsonl,save_json,digest,now
from vnbizgraph.collect import load_snapshot
from vnbizgraph.entities import EntityIndex,classify
from vnbizgraph.extract import Extractor

def main():
    records=read_json(ROOT/'data/manifests/historical-development.json')['records']
    revisions={(r['language'],r['page_id'],r['revision_id']):r for r in records.values()}
    pins=read_json(ROOT/'data/processed/input_snapshot.json')['pages']
    current={(r['language'],r['page_id']):r for r in pins}
    pages=[]
    for (lang,pid,rid),r in sorted(revisions.items()):
        latest=current[lang,pid]
        if latest['revision_id']==rid or latest['title']!=r['title']:continue
        p=read_json(ROOT/f'data/raw_revisions/{lang}/{pid}-{rid}.json')
        assert p['sha256']==digest(p['wikitext'])==r['sha256']
        if classify(p)=='Organization':pages.append(p)
    idx=EntityIndex(load_snapshot(ROOT/'data/processed/input_snapshot.json'))
    ex=Extractor(idx);ex.run(pages,persist=False)
    old={e['id'] for e in read_jsonl(ROOT/'data/processed/edges.jsonl')}
    novel=[]
    for edge in ex.edges.values():
        if edge['id'] in old:continue
        evidence=[ex.evidence[k] for k in edge['evidence_ids']]
        novel.append({'edge':edge,'source_name':idx.entities[edge['source']]['name'],'target_name':idx.entities[edge['target']]['name'],'observations':evidence})
    out={'at':now(),'requested_observations':len(records),'distinct_revisions':len(revisions),'eligible_earlier_revisions':len(pages),'observed_edges':len(ex.edges),'different_edge_ids':len(novel),
         'multiple_revisions':sum(len({(v['language'],v['revision_id']) for v in n['observations']})>1 for n in novel),'items':novel,
         'qualification':'Historical probe. Different edge IDs require reconciliation with the full graph; not yet counted.'}
    save_json(ROOT/'results/coverage_trial/historical_probe.json',out)
    print({k:v for k,v in out.items() if k!='items'})

if __name__=='__main__':main()
