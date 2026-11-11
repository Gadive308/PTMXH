"""Collect dated Wikipedia observations for fixed, already-developed corporate sources."""
import argparse
import re
from urllib.parse import quote
from vnbizgraph.collect import WikiClient
from vnbizgraph.storage import ROOT,read_json,read_jsonl,save_json,digest,now

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--limit',type=int,default=24)
    args=parser.parse_args()
    panel={(p['language'],p['page_id']) for p in read_json(ROOT/'data/manifests/coverage-trial.json')['pages']}
    survey=read_jsonl(ROOT/'data/processed/page_survey.jsonl')
    pool=[r for r in survey if (r['language'],r['page_id']) in panel and r['entity_type']=='Organization' and r['in_scope']]
    pool.sort(key=lambda r:(-r['candidates'],-r['relation_sentences'],r['language'],r['page_id']))
    archive=ROOT/'data/manifests/historical-development.json'
    manifest=read_json(archive,{'records':{},'absent':[],'created_at':now()})
    client=WikiClient()
    for p in pool[:args.limit]:
        lang=p['language'];pid=p['page_id']
        for year in (2014,2019,2023):
            key=f'{lang}:{pid}:{year}'
            if key in manifest['records'] or key in manifest['absent']:continue
            reply=client.get(lang,pageids=pid,prop='revisions',rvstart=f'{year}-12-31T23:59:59Z',rvdir='older',rvlimit=1,rvprop='ids|timestamp|content',rvslots='main')
            page=reply['query']['pages'][0];rels=page.get('revisions',[])
            if not rels or 'content' not in rels[0]['slots']['main']:
                manifest['absent'].append(key)
            else:
                revision=rels[0];rid=revision['revid'];text=revision['slots']['main']['content']
                row={'language':lang,'page_id':pid,'title':page['title'],'revision_id':rid,'revision_timestamp':revision['timestamp'],
                     'retrieved_at':reply['_retrieved_at'],'url':f'https://{lang}.wikipedia.org/wiki/'+quote(page['title'].replace(' ','_')),
                     'revision_url':f'https://{lang}.wikipedia.org/w/index.php?oldid={rid}','sha256':digest(text),'wikitext':text,
                     'langlinks':[],'categories':re.findall(r'\[\[((?:Category|Thể loại):[^\]|]+)',text,re.I)}
                path=ROOT/f'data/raw_revisions/{lang}/{pid}-{rid}.json'
                if not path.exists():save_json(path,row)
                manifest['records'][key]={k:row[k] for k in ('language','page_id','title','revision_id','revision_timestamp','sha256')}
            save_json(archive,manifest)
        print(p['title'],len(manifest['records']),'dated observations',flush=True)

if __name__=='__main__':main()
