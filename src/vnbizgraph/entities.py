import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
import mwparserfromhell as mw
from .storage import ROOT, read_json, digest

def norm(s):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s).replace('_',' ')).strip().casefold()

def strip_refs(text):
    # Match self-closing refs first. Otherwise <ref name=x/> is mistaken for
    # an opening tag and consumes prose/headings up to the next </ref>.
    text=re.sub(r'<ref\b[^>]*/\s*>|<ref\b[^>]*>.*?</ref\s*>','',text,flags=re.I|re.S)
    text=re.sub(r'<!--.*?-->','',text,flags=re.S)
    return text

def plain(text):
    code=mw.parse(strip_refs(text))
    for template in reversed(code.filter_templates()):
        name=norm(str(template.name))
        replacement=None
        if name in ('ubl','unbulleted list','bulleted list','bullet list','plainlist','plain list','hlist','flatlist','flat list'):
            replacement=' ; '.join(str(p.value) for p in template.params if str(p.name).strip().isdigit())
        elif name in ('start date','start date and age','end date','end date and age','birth date','birth date and age','ngày bắt đầu','ngày bắt đầu và tuổi','ngày kết thúc','ngày sinh','ngày sinh và tuổi'):
            values=[str(p.value).strip() for p in template.params if str(p.name).strip().isdigit()]
            replacement='-'.join(v.zfill(2) if i>0 else v for i,v in enumerate(values[:3]))
        elif name in ('lang','langx','nowrap','nobold','small','noitalic','ill'):
            values=[str(p.value) for p in template.params if str(p.name).strip().isdigit()]
            replacement=(values[1] if name in ('lang','langx') and len(values)>1 else values[0]) if values else ''
        if replacement is not None:
            try: code.replace(template,replacement)
            except ValueError: pass
    return re.sub(r'\s+',' ',code.strip_code()).strip()

@lru_cache(maxsize=12000)
def _infoboxes(text):
    return [t for t in mw.parse(text).filter_templates() if re.search(r'infobox|(?:thông tin|tóm tắt về) (?:công ty|nhân vật|viên chức|tổ chức|hãng hàng không)',norm(str(t.name)))]

def infoboxes(page):
    # These parsed templates are read-only. Cache avoids reparsing each article
    # for classification, scope, aliases, lifespan and structured extraction.
    return _infoboxes(page['wikitext'])

def classify(page):
    text=page['wikitext']
    if re.search(r'\{\{\s*Infobox exchange\b',text,re.I) and exchange_codes(page):
        return 'Organization'
    lead=text.split('\n==')[0]
    cats=' '.join(page['categories']).casefold()
    if norm(page['title']).startswith(('list of ','danh sách ')) or norm(page['title']) in {'businessperson','businessman','businesswoman','entrepreneur','billionaire','founder','chairperson','chief executive officer','doanh nhân','thương nhân','tỷ phú','tỉ phú','nhà sáng lập','chủ tịch','giám đốc','tổng giám đốc điều hành','hội đồng quản trị','board of directors','ngân hàng thương mại cổ phần','ngân hàng thương mại','commercial bank'}:
        return None
    if norm(page['title']) in {'company','corporation','joint-stock company','subsidiary','corporate group','business','bank','công ty','công ty con','công ty cổ phần','tập đoàn','doanh nghiệp','ngân hàng','công ty trách nhiệm hữu hạn','tổng công ty','công ty đại chúng','công ty tư nhân','công ty nhà nước','doanh nghiệp nhà nước','doanh nghiệp tư nhân','public company','public limited company','private company','state-owned enterprise','limited liability company','joint venture','liên doanh'}:
        return None
    if re.search(r'central banks|ngân hàng trung ương|government ministries|government agencies|bộ của việt nam|loại hình doanh nghiệp|types of business|corporate law|cơ quan (?:trực thuộc|thuộc) chính phủ|đơn vị sự nghiệp công lập',cats):
        return None
    if re.search(r'cơ quan trực thuộc (?:Chính phủ|Quốc hội)|là cơ quan ngôn luận',plain(lead)[:1600],re.I):
        return None
    if re.search(r'\{\{(?:disambiguation|disambig|định hướng|hndis)\b',text,re.I) or '(định hướng)' in page['title'] or '(disambiguation)' in page['title']:
        return None
    templates=' '.join(norm(str(t.name)) for t in infoboxes(page))
    if re.search(r'infobox (?:company|airline|bank)|(?:thông tin|tóm tắt về) (?:công ty|hãng hàng không)',templates):
        return 'Organization'
    if re.search(r'infobox (?:person|officeholder)|thông tin (?:nhân vật|viên chức)',templates):
        return 'Person'
    if re.search(r'businesspeople|doanh nhân|tỷ phú|billionaires',cats):
        return 'Person'
    if re.search(r'companies (?:of|based|established)|banks of|airlines of|công ty.*(?:việt nam|thành lập|trụ sở)|doanh nghiệp việt nam|ngân hàng (?:việt nam|thương mại)',cats) and re.search(r'\b(?:is|was|là)\s+[^.;!?]{0,110}?\b(?:company|corporation|conglomerate|bank|airline|doanh nghiệp|công ty|tập đoàn|ngân hàng|hãng hàng không|nhà cung cấp)',plain(lead)[:1600],re.I):
        return 'Organization'
    return None

def vietnam_scope(page,entity_type=None):
    for category in page['categories']:
        category=category.casefold()
        if re.search(r'nước ngoài|foreign companies|operations in',category): continue
        if re.search(r'(?:vietnamese.*(?:businesspeople|billionaires|entrepreneurs)|(?:companies|banks|airlines|brands) (?:of|based in) vietnam|(?:doanh nghiệp|doanh nhân|công ty|ngân hàng).*việt nam)',category):
            return True
    for box in infoboxes(page):
        for p in box.params:
            if norm(str(p.name)) in ('hq location country','location country','country','trụ sở','trụ sở chính','hội sở','location','headquarters') and re.search(r'Vietnam|Việt Nam|\{\{\s*(?:VIE|VNM)\s*\}\}',str(p.value),re.I):
                return True
            if entity_type=='Person' and norm(str(p.name)) in ('nationality','citizenship','quốc tịch') and re.search(r'Vietnamese|Vietnam|Việt Nam',plain(str(p.value)),re.I):return True
            if entity_type=='Person' and norm(str(p.name)) in ('nationality','citizenship','quốc tịch') and re.fullmatch(r'\s*\{\{\s*(?:VNM|VIE)\s*\}\}\s*',str(p.value),re.I):return True
    # Limit this fallback to the article subject's first definition sentence.
    # A later reference to a Vietnamese partner does not change a foreign firm.
    lead=plain(page['wikitext'].split('\n==')[0]).split('. ')[0][:600]
    if entity_type=='Person' and re.search(r'\blà\s+(?:(?:một|nam|nữ|cựu)\s+)*(?:doanh nhân|chính khách|chính trị gia|kỹ sư|nhà quản lý|luật sư|nhà kinh tế|nhà báo|sĩ quan|nhà ngoại giao)\s+(?:người\s+)?Việt Nam\b',lead,re.I):return True
    if entity_type=='Person' and re.search(r'\b(?:is|was) (?:a|an) Vietnamese\b|\blà\b[^.;]{0,100}\bngười Việt Nam\b',lead,re.I):return True
    if entity_type=='Organization' and re.search(r'\b(?:is|was) (?:a|an) Vietnamese\b[^.;]{0,70}\b(?:company|corporation|bank|airline)|\blà\b[^.;]{0,80}\b(?:công ty|doanh nghiệp|tập đoàn) (?:của )?Việt Nam\b',lead,re.I):return True
    return False

def exchange_codes(page):
    if not re.search(r'\{\{\s*Infobox exchange\b',page['wikitext'],re.I):return []
    lead=plain(page['wikitext'].split('\n==')[0])
    title=page['title']
    match=re.search(re.escape(title)+r'\s*\(([^)]{1,120})\)',lead,re.I)
    if not match:return []
    codes=re.findall(r'\b[A-Z]{2,6}\b',match[1])
    # Require a corporate-status statement about this named exchange.
    body=norm(plain(page['wikitext'])).replace('tp.hcm','thành phố hồ chí minh')
    names=[norm(title)]+[norm(c) for c in codes]
    if not any(re.search(r'(?<!\w)'+re.escape(n)+r'\s+(?:hiện |đã )?(?:là|trở thành) công ty con',body) for n in names):return []
    return codes

class EntityIndex:
    def __init__(self,pages):
        self.pages=pages
        self.by_title={(p['language'],norm(p['title'])):p for p in pages}
        self.types={(p['language'],p['page_id']):classify(p) for p in pages}
        parent={k:k for k,t in self.types.items() if t}
        def find(a):
            while parent[a]!=a:
                parent[a]=parent[parent[a]]; a=parent[a]
            return a
        self.merge_log=[]
        for p in pages:
            a=(p['language'],p['page_id'])
            if a not in parent: continue
            for ll in p['langlinks']:
                q=self.by_title.get((ll['lang'],norm(ll.get('title',ll.get('*','')))))
                if not q: continue
                b=(q['language'],q['page_id'])
                if b in parent and self.types[a]==self.types[b]:
                    x,y=find(a),find(b)
                    if x!=y:
                        parent[max(x,y)]=min(x,y)
                        self.merge_log.append({'a':list(a),'b':list(b),'method':'Wikipedia language link','source':p['revision_url']})
        groups=defaultdict(list)
        for p in pages:
            key=(p['language'],p['page_id'])
            if key in parent: groups[find(key)].append(p)
        self.entities={}
        self.page_entity={}
        self.aliases=defaultdict(set)
        for root,ps in groups.items():
            eid=f'wp:{root[0]}:{root[1]}'
            preferred=next((p for p in ps if p['language']=='vi'),ps[0])
            e={'id':eid,'name':preferred['title'],'type':self.types[root],'in_vietnam_scope':any(vietnam_scope(p,self.types[root]) for p in ps),'aliases':[], 'pages':[{k:p[k] for k in ('language','page_id','title','url','revision_id','revision_url')} for p in ps]}
            for p in ps:
                self.page_entity[(p['language'],p['page_id'])]=eid
                names={p['title']}
                intro=mw.parse(strip_refs(p['wikitext'].split('\n==')[0]))
                for template in list(intro.filter_templates(recursive=False)):
                    try: intro.remove(template)
                    except ValueError: pass
                introduction=str(intro).strip().split('\n\n')[0]
                if e['type']=='Organization':
                    opening=plain(introduction)[:400]
                    alias=re.search(r'\(\s*(?:(?:hay |thường )?(?:còn )?(?:được )?gọi (?:tắt )?là|viết tắt (?:là )?|abbreviated as|also known as)\s+([\wÀ-ỹ -]{2,55})\s*[;),]',opening,re.I)
                    if alias and alias[1].strip()[0].isupper():
                        value=alias[1].strip()
                        names.add(value)
                        e.setdefault('alias_evidence',[]).append({'alias':value,'field':'lead','revision_url':p['revision_url'],'basis':'explicit parenthetical corporate alias'})
                identity_prefix=re.split(r'\b(?:is|was|là)\b',introduction,maxsplit=1,flags=re.I)[0]
                names.update(plain(n) for n in re.findall(r"'''(.*?)'''",identity_prefix) if 3<=len(plain(n))<=100)
                for t in infoboxes(p):
                    for par in t.params:
                        if norm(str(par.name)) in ('name','company name','native name','tên','tên bản địa','tên gọi','other names','tên khác','tên đầy đủ'):
                            v=plain(str(par.value))
                            if 3<=len(v)<=100 and not re.search(r'[;\n]|\([^)]{30,}',v): names.add(v)
                        if norm(str(par.name)) in ('former name','former names','tên cũ','tên trước đây'):
                            for v in plain(str(par.value)).split(';'):
                                alias=re.sub(r'\s*\((?:\d{4})[^)]*\)\s*$','',v).strip()
                                if 3<=len(alias)<=100 and not re.search(r'[{}<>]|\b(?:merged|acquired|sáp nhập|mua lại)\b',alias,re.I):
                                    names.add(alias)
                                    e.setdefault('alias_evidence',[]).append({'alias':alias,'field':norm(str(par.name)),'revision_url':p['revision_url'],'basis':'explicit former-name Infobox field; not predecessor inference'})
                for name in names:
                    self.aliases[(p['language'],norm(name))].add(eid)
                    e['aliases'].append(name)
            e['aliases']=sorted(set(e['aliases']))
            if e['type']=='Person':
                e['primary_names']=sorted({norm(p['title']) for p in ps}|{norm(re.sub(r'\s*\([^)]*\)\s*$','',p['title'])) for p in ps})
            death_years=set()
            if e['type']=='Person':
                for p in ps:
                    for box in infoboxes(p):
                        for field in box.params:
                            if norm(str(field.name)) in ('death date','ngày mất','mất'):
                                years=re.findall(r'(?<!\d)(?:1\d{3}|20\d{2})(?!\d)',str(field.value))
                                if years: death_years.add(int(years[0]))
            e['death_year']=next(iter(death_years)) if len(death_years)==1 else None
            self.entities[eid]=e
        for f in (ROOT/'data/raw').glob('*/aliases-*.json'):
            lang=f.parent.name
            redirects=read_json(f,[])
            # Resolve multi-step chains without name-based entity merging.
            for _ in range(4):
                for r in redirects:
                    ids=self.aliases.get((lang,norm(r['to'])),set())
                    # A redirect can point from a fictional role, product or another
                    # person to an actor/company article. It is not identity proof.
                    safe={eid for eid in ids if norm(r['from']) in {norm(a) for a in self.entities[eid]['aliases']}}
                    self.aliases[(lang,norm(r['from']))].update(safe)
        self.alias_patterns={}
        # Bare names can be ambiguous even when one page title is bare
        # and another has an occupation disambiguator. Explicit links still work.
        self.ambiguous_names=set()
        bases=defaultdict(set)
        for (lang,pid),eid in self.page_entity.items():
            e=self.entities[eid]
            p=next(p for p in e['pages'] if p['language']==lang and p['page_id']==pid)
            bases[(lang,norm(re.sub(r'\s*\([^)]*\)\s*$','',p['title'])))].add(eid)
        self.ambiguous_names={key for key,ids in bases.items() if len(ids)>1}
        for lang in ('vi','en'):
            def usable_alias(key,ids):
                entity=self.entities[next(iter(ids))]
                # A stage-name article's birth-name alias is not sufficient to
                # identify an unlinked corporate officer with that common name.
                if entity['type']=='Person' and key[1] not in entity['primary_names']:return False
                if len(key[1])>=4:return True
                if len(key[1])!=3:return False
                return entity['type']=='Organization' and any(norm(a)==key[1] and a.isascii() and a.isupper() and a.isalpha() for a in entity['aliases'])
            aliases=[k[1] for k,v in self.aliases.items() if k[0]==lang and len(v)==1 and usable_alias(k,v) and k not in self.ambiguous_names]
            self.alias_patterns[lang]=re.compile(r'(?<!\w)('+ '|'.join(re.escape(a) for a in sorted(aliases,key=lambda a:(-len(a),a)))+r')(?!\w)',re.I) if aliases else None

    def resolve(self,lang,title):
        title=title.split('#')[0].strip()
        ids=self.aliases.get((lang,norm(title)),set())
        return next(iter(ids)) if len(ids)==1 else None

    def resolve_link(self,lang,title):
        target=norm(title.split('#')[0].strip())
        page=self.by_title.get((lang,target))
        if page is not None:
            return self.page_entity.get((lang,page['page_id']))
        eid=self.resolve(lang,title)
        # A link to a secondary personal name does not establish that its
        # target is the article from whose Infobox that name was learned.
        if eid and self.entities[eid]['type']=='Person':return None
        return eid

    def linked_entities(self,lang,raw):
        found=[]
        for link in mw.parse(strip_refs(raw)).filter_wikilinks():
            title=str(link.title).strip()
            if ':' not in title:
                found.append((self.resolve_link(lang,title),title,plain(str(link.text or link.title))))
        return found

    def resolved_mentions(self,lang,raw):
        found=[x for x in self.linked_entities(lang,raw) if x[0]]
        seen={x[0] for x in found}
        text,mentions=self.mark(lang,raw)
        for a,b,eid in mentions:
            if eid not in seen:
                found.append((eid,self.entities[eid]['name'],text[a:b]))
                seen.add(eid)
        return found

    def mark(self,lang,raw):
        code=mw.parse(strip_refs(raw))
        for link in code.filter_wikilinks():
            eid=self.resolve_link(lang,str(link.title))
            if eid:
                code.replace(link,' ENTITY'+eid.replace(':','Z')+' ')
        text=plain(str(code))
        mentions=[]
        occupied=[]
        for m in re.finditer(r'ENTITY(wpZ(?:en|vi)Z\d+)',text):
            mentions.append((m.start(),m.end(),m[1].replace('Z',':')))
            occupied.append((m.start(),m.end()))
        pattern=self.alias_patterns[lang]
        if pattern:
            for m in pattern.finditer(text):
                if not any(a<m.end() and m.start()<b for a,b in occupied):
                    # A shorter alias inside an unresolved longer proper name
                    # (Vincom Retail; Sài Gòn-Hà Nội) is not that entity.
                    continuation=re.match(r'^(?:\s+|\s*[-–—]\s*)([^\W\d_][\w\'-]*)',text[m.end():],re.UNICODE)
                    if continuation and continuation[1][0].isupper() and continuation[1].casefold() not in {'ceo','chairman','chairperson','president','chủ','tổng','là'}:continue
                    eid=self.resolve(lang,m[0])
                    if eid: mentions.append((m.start(),m.end(),eid))
        return text,sorted(mentions)
