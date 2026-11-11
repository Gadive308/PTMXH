"""Sample historical corporate article editions by year, fetching revision bodies in batches."""
import argparse
import re
from urllib.parse import quote
from vnbizgraph.collect import WikiClient
from vnbizgraph.storage import ROOT,digest,now,read_json,read_jsonl,save_json

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--limit',type=int,default=100)
    sources=parser.add_mutually_exclusive_group()
    sources.add_argument('--people',action='store_true')
    sources.add_argument('--lists',action='store_true',help='Vietnam business lists with accepted direct core relations in the current graph')
    sources.add_argument('--earlier',action='store_true',help='Recover earlier annual observations for corporate pages truncated at 500 revisions')
    args=parser.parse_args()
    kind='Person' if args.people else 'Organization'
    surveyed=read_jsonl(ROOT/'data/processed/page_survey.jsonl')
    pool={}
    list_sources=set()
    if args.lists:
        edges=read_jsonl(ROOT/'data/processed/edges.jsonl')
        used={i for e in edges if e['type'] not in ('LISTED_ON','MEMBER_COMPANY_OF') for i in e['evidence_ids']}
        list_sources={(v['language'],v['page_id']) for v in read_jsonl(ROOT/'data/processed/evidence.jsonl') if v['id'] in used}
    for r in surveyed:
        key=(r['language'],r['page_id'])
        eligible=(r['source_mode']=='vietnam_list' and key in list_sources) if args.lists else (r['entity_type']==kind and r['in_scope'])
        if eligible and (key not in pool or r['candidates']>pool[key]['candidates']):pool[key]=r
    cutoffs={}
    if args.earlier:
        previous=read_json(ROOT/'data/manifests/historical-expanded.json')
        for key,entry in previous['completed_sources'].items():
            if not entry['earlier_history_exists']:continue
            lang=key.split(':')[0]
            years=[int(previous['records'][f'{lang}:{rid}']['revision_timestamp'][:4]) for rid in entry['selected_revision_ids'] if f'{lang}:{rid}' in previous['records']]
            if years:cutoffs[key]=min(years)-1
        pool={k:r for k,r in pool.items() if f'{k[0]}:{k[1]}' in cutoffs}
    ranked=sorted(pool.values(),key=lambda r:(-r['candidates'],-r['relation_sentences'],r['language'],r['page_id']))[:args.limit]
    client=WikiClient();output=ROOT/'data/manifests'/('historical-earlier.json' if args.earlier else 'historical-lists.json' if args.lists else 'historical-people.json' if args.people else 'historical-expanded.json')
    manifest=read_json(output,{'created_at':now(),'records':{},'completed_sources':{},'method':'Latest observed revision on or before each cutoff. At most 500 timestamp records per article; dates earlier than retrieved history may have no selection.'})
    for start in range(0,len(ranked),10):
        batch=[r for r in ranked[start:start+10] if f"{r['language']}:{r['page_id']}" not in manifest['completed_sources']]
        for lang in ('vi','en'):
            group=[r for r in batch if r['language']==lang]
            needed={};completed={}
            for row in group:
                pid=row['page_id'];key=f'{lang}:{pid}'
                end=cutoffs.get(key,2025)
                response=client.get(lang,pageids=pid,prop='revisions',rvlimit=500,rvprop='ids|timestamp',rvstart=f'{end}-12-31T23:59:59Z')
                page=response['query']['pages'][0];revs=page.get('revisions',[])
                ids=[]
                for year in (range(2001,end+1) if args.earlier else (2008,2010,2012,2014,2016,2018,2020,2022,2024,2025)):
                    hit=next((r for r in revs if int(r['timestamp'][:4])<=year),None)
                    if hit:
                        rid=hit['revid'];ids.append(rid);needed[rid]=(pid,page['title'])
                completed[key]={'selected_revision_ids':sorted(set(ids)),'timestamp_records':len(revs),'earlier_history_exists':'continue' in response}
            fetch=[]
            for rid,(pid,title) in needed.items():
                path=ROOT/f'data/raw_revisions/{lang}/{pid}-{rid}.json'
                if path.exists():
                    page=read_json(path);manifest['records'][f'{lang}:{rid}']={k:page[k] for k in ('language','page_id','title','revision_id','revision_timestamp','sha256')}
                else:fetch.append(rid)
            for i in range(0,len(fetch),20):
                request=fetch[i:i+20]
                reply=client.get(lang,revids='|'.join(map(str,request)),prop='revisions',rvprop='ids|timestamp|content',rvslots='main')
                for returned in reply['query']['pages']:
                    for rev in returned.get('revisions',[]):
                        rid=rev['revid']
                        if rid not in needed or 'content' not in rev['slots']['main']:continue
                        pid,title=needed[rid]
                        if pid!=returned['pageid']:raise ValueError('Revision has unexpected page ID')
                        text=rev['slots']['main']['content']
                        item={'language':lang,'page_id':pid,'title':title,'revision_id':rid,'revision_timestamp':rev['timestamp'],'sha256':digest(text)}
                        page=dict(item,wikitext=text,retrieved_at=reply['_retrieved_at'],url=f'https://{lang}.wikipedia.org/wiki/'+quote(title.replace(' ','_')),
                                  revision_url=f'https://{lang}.wikipedia.org/w/index.php?oldid={rid}',langlinks=[],categories=re.findall(r'\[\[((?:Thể loại|Category):[^|\]]+)',text,re.I))
                        save_json(ROOT/f'data/raw_revisions/{lang}/{pid}-{rid}.json',page)
                        manifest['records'][f'{lang}:{rid}']=item
            for key,item in completed.items():
                item['unavailable_revision_ids']=[rid for rid in item['selected_revision_ids'] if f'{lang}:{rid}' not in manifest['records']]
                manifest['completed_sources'][key]=item
            save_json(output,manifest)
        print(len(manifest['completed_sources']),'sources,',len(manifest['records']),'archived editions',flush=True)

if __name__=='__main__':main()
