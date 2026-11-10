"""Resume targeted Wikipedia discovery without refetching attempted titles."""
import argparse
from collections import Counter
from vnbizgraph.collect import WikiClient,load_pages
from vnbizgraph.entities import norm
from vnbizgraph.storage import ROOT,now,read_json,read_jsonl,save_json,digest

QUERIES={
 'vi':['"công ty con"','"các công ty thành viên"','"thành viên hội đồng quản trị"','"bổ nhiệm" "tổng giám đốc"','"miễn nhiệm" "tổng giám đốc"','"mua lại" "cổ phần"','"thoái vốn"','"sáp nhập" "công ty"'],
 'en':['"Vietnam" "subsidiaries"','"Vietnamese" "chairman"','"Vietnam" "appointed" "CEO"','"Vietnam" "acquired"','"Vietnam" "divested"']}

def attempted():
    keys={(p['language'],norm(p['title'])) for p in load_pages()}
    for path in (ROOT/'data/raw').glob('*/aliases-*.json'):
        keys.update((path.parent.name,norm(r['from'])) for r in read_json(path,[]))
    for path in (ROOT/'data/manifests/requests').glob('*.json'):
        record=read_json(path)
        alias_file=ROOT/'data/raw'/record['language']/('aliases-'+path.stem.split('-',1)[1]+'.json')
        # Legacy requests were logged before page processing. A crash before
        # alias creation must not mark all remaining valid titles as completed.
        complete=bool(record.get('completed_at')) if record.get('manifest_version')==2 else alias_file.exists()
        titles=record['requested_titles'] if complete else record.get('missing_titles',[])
        keys.update((record['language'],norm(t)) for t in titles)
    return keys

def main():
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['categories','search','neighbors'])
    parser.add_argument('--language',choices=['vi','en']);parser.add_argument('--depth',type=int,default=5)
    parser.add_argument('--limit',type=int,default=2000);parser.add_argument('--per-query',type=int,default=150)
    args=parser.parse_args();client=WikiClient();seen=attempted();start=now()
    for lang in ([args.language] if args.language else ('vi','en')):
        titles=[];trace=[]
        if args.mode=='categories':titles=client.discover(lang,args.depth,args.limit)
        elif args.mode=='search':
            for query in QUERIES[lang]:
                offset=0;found=[]
                while len(found)<args.per_query:
                    result=client.get(lang,list='search',srsearch=query,srnamespace=0,srlimit=50,sroffset=offset)
                    batch=result.get('query',{}).get('search',[]);found.extend(r['title'] for r in batch)
                    trace.append({'query':query,'offset':offset,'titles':[r['title'] for r in batch],'retrieved_at':result['_retrieved_at']})
                    if 'continue' not in result or not batch:break
                    offset=result['continue']['sroffset']
                titles.extend(found[:args.per_query]);print(f'Search {lang}: {query}: {len(found)} results',flush=True)
        else:
            titles=read_json(ROOT/'data/processed/neighbor_requests.json',{}).get(lang,[])
            for entity in read_jsonl(ROOT/'data/processed/nodes.jsonl'):
                if entity['pages']:continue
                if any(m['language']==lang for m in entity.get('mentions',[])):titles.append(entity['name'])
        titles=list(dict.fromkeys(titles));pending=[t for t in titles if (lang,norm(t)) not in seen and ':' not in t][:args.limit]
        record={'started_at':start,'mode':args.mode,'language':lang,'discovered':len(titles),'already_attempted':sum((lang,norm(t)) in seen for t in titles),'selected':pending,'trace':trace}
        path=ROOT/'data/manifests'/f'targeted-{args.mode}-{lang}-{digest(start)[:10]}.json';save_json(path,record)
        print(f'{lang}: {len(titles)} discovered, {len(pending)} new titles to fetch',flush=True)
        client.fetch(lang,pending)
        record['completed_at']=now();save_json(path,record)
        seen.update((lang,norm(t)) for t in pending)
    print('Stored pages:',len(load_pages()),flush=True)

if __name__=='__main__':main()
