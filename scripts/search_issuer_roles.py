"""Find Vietnamese Wikipedia articles mentioning an issuer and a leadership term."""
import argparse
import re
from vnbizgraph.collect import WikiClient
from vnbizgraph.storage import ROOT, read_json, read_jsonl, save_json

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--limit',type=int,default=30)
    args=parser.parse_args()
    directory=ROOT/'data/processed'
    nodes={n['id']:n for n in read_jsonl(directory/'nodes.jsonl')}
    edges=read_jsonl(directory/'edges.jsonl')
    issuers={e['source'] for e in edges if e['type']=='LISTED_ON'}
    core={e[k] for e in edges if e['type']!='LISTED_ON' for k in ('source','target')}
    names=[]
    for eid in sorted(issuers-core):
        suffix=re.sub(r'^(?:Tổng )?Công ty\s+(?:(?:cổ phần|CP|TNHH|MTV)\s+)+','',nodes[eid]['name'],flags=re.I).strip()
        if not 3<=len(suffix.split())<=7 or '"' in suffix or suffix==nodes[eid]['name']:continue
        names.append(suffix)
    out=ROOT/'data/manifests/issuer-role-search.json'
    data=read_json(out,{'queries':{}})
    client=WikiClient()
    known={int(p.stem) for p in (ROOT/'data/raw/vi').glob('*.json') if p.stem.isdigit()}
    new={}
    for name in names[:args.limit]:
        query=f'"{name}" ("chủ tịch" OR "giám đốc" OR "cổ đông")'
        if query not in data['queries']:
            reply=client.get('vi',list='search',srsearch=query,srnamespace=0,srlimit=15)
            data['queries'][query]=[{'page_id':hit['pageid'],'title':hit['title']} for hit in reply['query']['search']]
            save_json(out,data)
        for hit in data['queries'][query]:
            if hit['page_id'] not in known:new[hit['page_id']]=hit['title']
    data['newly_selected']={**data.get('newly_selected',{}),**{str(k):v for k,v in new.items()}}
    save_json(out,data)
    client.fetch('vi',list(new.values()))
    print(len(data['queries']),'queries;',len(new),'additional articles in this batch')

if __name__=='__main__':main()
