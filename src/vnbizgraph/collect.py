"""Only vi/en Wikipedia may supply research data. Never follow references."""
import argparse
import json
import time
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, urlparse
import requests
from .storage import ROOT, digest, now, read_json, save_json

ROOT_CATEGORIES = {
    'en': ['Companies of Vietnam', 'Vietnamese businesspeople'],
    'vi': ['Công ty Việt Nam', 'Doanh nhân Việt Nam', 'Ngân hàng Việt Nam'],
}
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
SEEDS = {
 'en': ['Vingroup','VinFast','Vinhomes','Vincom Retail','Masan Group','FPT Corporation','Viettel','VNPT','Vietnam Airlines','VietJet Air','Bamboo Airways','Vinamilk','TH Group','Hoa Phat Group','Hoa Sen Group','Truong Hai Auto Corporation','Thanh Cong Group','Sovico Group','Sun Group','BRG Group','Geleximco','T&T Group','Novaland Group','Saigon Beer-Alcohol-Beverage Corporation','Habeco','Petrovietnam','Petrolimex','Vietnam Electricity','Vietnam National Coal and Mineral Industries Group','Vinatex','Vietnam Rubber Group','BIDV','Vietcombank','Vietinbank','Techcombank','VPBank','Military Commercial Joint Stock Bank','Asia Commercial Bank','Sacombank','HDBank','SHB','Eximbank (Vietnam)','SeABank','VNG Corporation','MoMo (company)','Tiki (company)','VNPAY','Vietravel','Saigontourist','Trung Nguyen','Highlands Coffee','The Coffee House','Kido Group','Digiworld','Mobile World','PNJ','Duc Giang Chemicals','FLC Group','Gemadept','REE Corporation'],
 'vi': ['Phạm Nhật Vượng','Nguyễn Thị Phương Thảo','Trần Đình Long','Trương Gia Bình','Trương Ngọc Ánh','Đặng Lê Nguyên Vũ','Mai Kiều Liên','Đoàn Nguyên Đức','Trần Bá Dương','Hồ Hùng Anh','Nguyễn Đăng Quang','Nguyễn Đức Tài','Đặng Văn Thành','Đặng Thị Hoàng Yến','Đặng Thành Tâm','Trịnh Văn Quyết','Dương Công Minh','Đỗ Anh Tuấn','Nguyễn Thành Nam','Lê Hồng Minh','Lê Viết Lam','Đỗ Quang Hiển','Nguyễn Thị Nga','Nguyễn Văn Đạt','Nguyễn Văn Tuấn','Nguyễn Duy Hưng','Trần Lệ Nguyên','Johnathan Hạnh Nguyễn','Lý Quí Trung','Đặng Hoàng Tâm','Bùi Thành Nhơn','Đỗ Minh Phú','Võ Quốc Thắng','Nguyễn Thị Mai Thanh','Phạm Thanh Hưng','Nguyễn Hòa Bình','Nguyễn Xuân Phú','Đặng Hồng Anh','Nguyễn Thị Phương Anh','Trần Trọng Kiên'],
}

class WikiClient:
    def __init__(self, delay=6.2):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = 'VNBusinessGraph/0.1 (academic local research; cached; max 2 requests/second)'
        self.delay = delay
        self.last = 0

    def get(self, lang, **params):
        if lang not in ('vi','en'):
            raise ValueError('Only vi/en Wikipedia is allowed')
        params = dict(action='query', format='json', formatversion=2, maxlag=5, **params)
        url = f'https://{lang}.wikipedia.org/w/api.php'
        key = digest(url + json.dumps(params, sort_keys=True, ensure_ascii=False))
        path = ROOT / 'data/cache' / f'{key}.json'
        cached = read_json(path)
        if cached is not None:
            return cached
        for attempt in range(5):
            time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
            try:
                response = self.session.get(url, params=params, timeout=(15,90), allow_redirects=False)
                self.last = time.monotonic()
                if response.status_code == 429:
                    wait = min(60, max(15, int(response.headers.get('Retry-After','30'))))
                    print(f'rate limit: waiting {wait}s',flush=True)
                    time.sleep(wait)
                response.raise_for_status()
                value = response.json()
                if 'error' in value:
                    raise RuntimeError(str(value['error']))
                value['_retrieved_at'] = now()
                save_json(path, value)
                return value
            except (requests.RequestException, ValueError, RuntimeError) as exc:
                if attempt == 4:
                    raise
                print(f'retry {lang} {attempt+1}: {exc}', flush=True)
                time.sleep(min(30, 2 ** (attempt+1)))

    def fetch(self, lang, titles):
        count = 0
        titles = list(dict.fromkeys(titles))
        for start in range(0, len(titles), 20):
            group = titles[start:start+20]
            value = self.get(lang, titles='|'.join(group), redirects=1,
                prop='revisions|langlinks|categories', rvprop='ids|timestamp|content', rvslots='main',
                lllang='vi' if lang=='en' else 'en', lllimit='max', cllimit='max')
            initial = value
            returned=value.get('query',{}).get('pages',[])
            missing=[p['title'] for p in returned if 'missing' in p]
            invalid=[{'title':p.get('title'),'reason':p.get('invalidreason','missing pageid')} for p in returned if 'invalid' in p or ('pageid' not in p and 'missing' not in p)]
            request_path=ROOT/'data/manifests/requests'/f'{lang}-{digest("|".join(group))[:12]}.json'
            request_record={'language':lang,'requested_titles':group,'missing_titles':missing,'invalid_titles':invalid,'retrieved_at':initial['_retrieved_at'],'state':'processing','manifest_version':2}
            save_json(request_path,request_record)
            pages = {p['pageid']:p for p in returned if 'missing' not in p and 'invalid' not in p and 'pageid' in p}
            # Categories may continue even in a 20-page batch. Preserve every page.
            while 'continue' in value:
                value = self.get(lang, titles='|'.join(group), redirects=1,
                    prop='revisions|langlinks|categories', rvprop='ids|timestamp|content', rvslots='main',
                    lllang='vi' if lang=='en' else 'en', lllimit='max', cllimit='max', **value['continue'])
                for extra in value.get('query',{}).get('pages',[]):
                    if extra.get('pageid') in pages:
                        for field in ('langlinks','categories'):
                            pages[extra['pageid']].setdefault(field,[]).extend(extra.get(field,[]))
            aliases = initial.get('query',{}).get('redirects',[]) + initial.get('query',{}).get('normalized',[])
            save_json(ROOT/'data/raw'/lang/f'aliases-{digest("|".join(group))[:12]}.json', aliases)
            for page in pages.values():
                if page.get('ns') != 0 or not page.get('revisions'):
                    continue
                revision = page['revisions'][0]
                item = {
                    'language':lang, 'page_id':page['pageid'], 'title':page['title'],
                    'revision_id':revision['revid'], 'revision_timestamp':revision['timestamp'],
                    'retrieved_at':initial['_retrieved_at'],
                    'url':f'https://{lang}.wikipedia.org/wiki/{quote(page["title"].replace(" ","_"))}',
                    'revision_url':f'https://{lang}.wikipedia.org/w/index.php?oldid={revision["revid"]}',
                    'langlinks':page.get('langlinks',[]), 'categories':[c['title'] for c in page.get('categories',[])],
                    'wikitext':revision['slots']['main']['content'],
                }
                item['sha256'] = digest(item['wikitext'])
                save_json(ROOT/'data/raw_revisions'/lang/f'{page["pageid"]}-{revision["revid"]}.json', item)
                save_json(ROOT/'data/raw'/lang/f'{page["pageid"]}.json', item)
                count += 1
            request_record.update(state='complete',completed_at=now())
            save_json(request_path,request_record)
            print(f'fetched {lang}: batch {start+1}-{start+len(group)}, {len(pages)} pages', flush=True)
        return count

    def discover(self, lang, depth=2, max_pages=1000):
        prefix = 'Category:' if lang=='en' else 'Thể loại:'
        queue = [(prefix+c,0) for c in ROOT_CATEGORIES[lang]]
        visited, articles, trace = set(), set(), []
        while queue and len(articles) < max_pages:
            category, level = queue.pop(0)
            if category in visited:
                continue
            visited.add(category)
            cont = {}
            while True:
                value = self.get(lang, list='categorymembers', cmtitle=category, cmlimit=500, **cont)
                members = value.get('query',{}).get('categorymembers',[])
                for member in members:
                    if member['ns']==0:
                        articles.add(member['title'])
                    elif member['ns']==14 and level<depth:
                        queue.append((member['title'],level+1))
                trace.append({'category':category,'depth':level,'members':len(members),'retrieved_at':value['_retrieved_at']})
                if 'continue' not in value:
                    break
                cont=value['continue']
            if len(visited)%10==0:
                print(f'discover {lang}: {len(visited)} categories, {len(articles)} titles',flush=True)
        save_json(ROOT/'data/manifests'/f'discovery-{lang}.json',{'titles':sorted(articles)[:max_pages],'trace':trace,'depth':depth,'cap':max_pages,'queue_remaining':len(queue)})
        return sorted(articles)[:max_pages]

def load_pages():
    paths=[p for p in sorted((ROOT/'data/raw').glob('*/*.json')) if p.stem.isdigit()]
    # Parallel local reads preserve path order; network requests stay serial.
    with ThreadPoolExecutor(max_workers=8) as pool:return list(pool.map(read_json,paths))

def load_snapshot(path,section='pages'):
    data=read_json(path)
    records=data['pages'] if section=='pages' else data.get(section,[])
    paths=[]
    for p in records:
        if p['language'] not in ('vi','en') or not isinstance(p['page_id'],int) or not isinstance(p['revision_id'],int):
            raise ValueError('Invalid snapshot page identity')
        paths.append(ROOT/'data/raw_revisions'/p['language']/f'{p["page_id"]}-{p["revision_id"]}.json')
    with ThreadPoolExecutor(max_workers=8) as pool:pages=list(pool.map(read_json,paths))
    for record,page in zip(records,pages):
        if page is None:raise ValueError('Snapshot revision missing: '+str(record))
        if (page['language'],page['page_id'],page['revision_id'],digest(page['wikitext']))!=(record['language'],record['page_id'],record['revision_id'],record['sha256']):
            raise ValueError('Snapshot identity/hash mismatch: '+str(record))
    return pages

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['pilot','expand','neighbors','remainder'])
    parser.add_argument('--limit',type=int,default=1000)
    parser.add_argument('--depth',type=int,default=2)
    parser.add_argument('--language',choices=['en','vi'])
    args=parser.parse_args()
    client=WikiClient()
    if args.stage=='pilot':
        frozen=read_json(ROOT/'data/manifests/pilot-pages.json')
        existing_keys={f'{p["language"]}:{p["page_id"]}' for p in load_pages()}
        if frozen and set(frozen).issubset(existing_keys):
            print(f'Reusing frozen pilot: {len(frozen)} source pages',flush=True)
            return
        save_json(ROOT/'data/manifests/pilot-seeds.json',SEEDS)
        for lang,titles in SEEDS.items(): client.fetch(lang,titles)
        if len(load_pages()) < 100:
            existing = {p['title'] for p in load_pages() if p['language']=='en'}
            discovered = client.discover('en', 1, 80)
            client.fetch('en', [t for t in discovered if t not in existing][:100-len(load_pages())])
        save_json(ROOT/'data/manifests/pilot-pages.json',[f'{p["language"]}:{p["page_id"]}' for p in load_pages()])
    elif args.stage=='expand':
        for lang in ([args.language] if args.language else ('en','vi')):
            client.fetch(lang,client.discover(lang,args.depth,args.limit))
    elif args.stage=='remainder':
        for lang in ([args.language] if args.language else ('en','vi')):
            frontier=read_json(ROOT/'data/manifests'/f'neighbor-frontier-{lang}.json',{})
            remaining=frontier.get('requested',[])[len(frontier.get('selected',[])):]
            client.fetch(lang,remaining)
            frontier['remainder_attempted']=len(remaining)
            frontier['remaining_unattempted']=0
            save_json(ROOT/'data/manifests'/f'neighbor-frontier-{lang}.json',frontier)
    else:
        from .entities import classify, norm
        requested=read_json(ROOT/'data/processed/neighbor_requests.json',{})
        counterparts={'en':[],'vi':[]}
        for p in load_pages():
            if not classify(p): continue
            for ll in p['langlinks']:
                if ll['lang'] in ('en','vi'):
                    counterparts[ll['lang']].append(ll.get('title',ll.get('*','')))
        existing={(p['language'],norm(p['title'])) for p in load_pages()}
        for lang in ('en','vi'):
            titles=list(dict.fromkeys(counterparts[lang]+requested.get(lang,[])))
            titles=[t for t in titles if (lang,norm(t)) not in existing]
            save_json(ROOT/'data/manifests'/f'neighbor-frontier-{lang}.json',{'requested':titles,'cap':args.limit,'selected':titles[:args.limit],'not_selected':len(titles[args.limit:])})
            client.fetch(lang,titles[:args.limit])
    print(json.dumps({'stored_pages':len(load_pages())}),flush=True)

if __name__=='__main__': main()
