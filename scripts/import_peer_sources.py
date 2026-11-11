"""Recover Wikipedia sources behind another run, never import its edge decisions."""
import csv
import json
import re
from urllib.parse import quote
from vnbizgraph.collect import WikiClient
from vnbizgraph.storage import ROOT, digest, now, read_json, read_jsonl, save_json

def main():
    directory=ROOT/'checkpoints/second-machine-c02222a/exports'
    baseline=ROOT/'checkpoints/coverage-2526/data/processed'
    snapshot=read_json(baseline/'input_snapshot.json')
    known={(r['language'],r['page_id']) for r in snapshot['pages']}
    local_edges={e['id'] for e in read_jsonl(baseline/'edges.jsonl')}
    revisions={}
    new_titles={'vi':set(),'en':set()}
    with (directory/'evidence.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            ids=set(json.loads(r['edge_ids'] or '[]'))
            if not ids:continue
            lang=r['language'];pid=int(r['page_id']);rid=int(r['revision_id'])
            if lang not in new_titles:raise ValueError('Invalid language')
            if (lang,pid) not in known:new_titles[lang].add(r['title'])
            elif not ids-local_edges:continue
            revisions[lang,rid]=(pid,r['title'])
    client=WikiClient()
    pins={(r['language'],r['page_id']):r for r in snapshot['pages']}
    selected={}
    resolver=read_json(ROOT/'data/manifests/peer-resolver-targets.json',[])
    for lang,titles in new_titles.items():
        extra={int(r['page_id']):r['title'] for r in resolver if r['language']==lang}
        client.fetch(lang,sorted(titles|set(extra.values())))
        page_ids={pid for (language,_),(pid,_) in revisions.items() if language==lang}|set(extra)
        for pid in sorted(page_ids):
            path=ROOT/f'data/raw/{lang}/{pid}.json'
            if (lang,pid) not in pins and path.exists():
                p=read_json(path)
                pins[lang,pid]={k:p[k] for k in ('language','page_id','title','revision_id','sha256')}
        missing=[rid for (language,rid),(pid,_) in revisions.items() if language==lang and not (ROOT/f'data/raw_revisions/{lang}/{pid}-{rid}.json').exists()]
        for start in range(0,len(missing),20):
            reply=client.get(lang,revids='|'.join(map(str,missing[start:start+20])),prop='revisions',rvprop='ids|timestamp|content',rvslots='main')
            for row in reply['query']['pages']:
                for rev in row.get('revisions',[]):
                    rid=rev['revid'];pid,title=revisions[lang,rid]
                    if pid!=row['pageid']:raise ValueError('Page identity mismatch')
                    body=rev['slots']['main'].get('content')
                    if body is None:continue
                    p=dict(language=lang,page_id=pid,title=row['title'],revision_id=rid,revision_timestamp=rev['timestamp'],wikitext=body,sha256=digest(body),
                           retrieved_at=reply['_retrieved_at'],url=f'https://{lang}.wikipedia.org/wiki/'+quote(row['title'].replace(' ','_')),revision_url=f'https://{lang}.wikipedia.org/w/index.php?oldid={rid}',
                           langlinks=[],categories=re.findall(r'\[\[((?:Thể loại|Category):[^|\]]+)',body,re.I))
                    save_json(ROOT/f'data/raw_revisions/{lang}/{pid}-{rid}.json',p)
    for (lang,rid),(pid,title) in revisions.items():
        p=read_json(ROOT/f'data/raw_revisions/{lang}/{pid}-{rid}.json')
        if p:selected[f'{lang}:{rid}']={k:p[k] for k in ('language','page_id','title','revision_id','sha256')}
    save_json(ROOT/'data/manifests/historical-peer.json',{'records':selected,'requested':len(revisions),'peer_commit':'c02222aec7f5ac816f6bca573d52b58043e5b2c9','retrieved_at':now()})
    snapshot['pages']=list(pins.values())
    save_json(ROOT/'data/manifests/peer-combined-input.json',snapshot)
    print(len(pins)-len(known),'new current pages;',len(selected),'verified revision files of',len(revisions),'requested')

if __name__=='__main__':main()
