"""Find additional Wikipedia sources by business predicates and Vietnamese context."""
import argparse
import re
from collections import defaultdict
from vnbizgraph.collect import WikiClient
from vnbizgraph.storage import ROOT,read_json,save_json,now

QUERIES={
    'vi':['"chủ tịch hội đồng quản trị" "Việt Nam"','"tổng giám đốc" "công ty cổ phần"','"doanh nhân" "sáng lập"',
          '"phó tổng giám đốc" "công ty"','"công ty con" "sở hữu" "Việt Nam"','"công ty thành viên" "tổng công ty"'],
    'en':['"Vietnamese" "founder" "company"','"Vietnam" "joint venture" "company"','"Vietnamese" "chairman" "company"']}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--language',choices=QUERIES,default='vi')
    parser.add_argument('--limit',type=int,default=200)
    parser.add_argument('--per-query',type=int,default=250)
    args=parser.parse_args();lang=args.language;client=WikiClient()
    known={int(p.stem) for p in (ROOT/'data/raw'/lang).glob('*.json') if p.stem.isdigit()}
    found=defaultdict(list);stats=[]
    for q in QUERIES[lang]:
        offset=0;total=0
        while offset<args.per_query:
            r=client.get(lang,list='search',srsearch=q,srnamespace=0,srlimit=min(50,args.per_query-offset),sroffset=offset)
            total=r['query']['searchinfo']['totalhits']
            for hit in r['query']['search']:
                if hit['pageid'] not in known:found[hit['pageid']].append((hit['title'],q,offset))
            if 'continue' not in r:break
            offset=r['continue']['sroffset']
        stats.append({'query':q,'total_hits':total});print(q,total,len(found),'unique new titles',flush=True)
    order=sorted(found,key=lambda pid:(-len(found[pid]),min(v[2] for v in found[pid]),pid))[:args.limit]
    record={'at':now(),'queries':stats,'uncached_candidates':len(found),'selected':{pid:found[pid][0][0] for pid in order}}
    output=ROOT/'data/manifests'/f'relation-search-{lang}-{len(known)}.json'
    save_json(output,record)
    client.fetch(lang,list(record['selected'].values()))
    record['completed_at']=now();save_json(output,record)

if __name__=='__main__':main()
