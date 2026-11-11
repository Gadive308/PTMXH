import argparse
import json
import re
from collections import Counter, defaultdict
import mwparserfromhell as mw
from .collect import load_pages
from .entities import EntityIndex, infoboxes, norm, plain, strip_refs
from .schema import RELATIONS, ROLE_PATTERNS
from .storage import ROOT, digest, now, read_json, save_json, write_jsonl

BLOCK = re.compile(r'\b(?:not|never|denied|plans? to|planned|proposed|proposal|intends? to|would|will|agreed to|agreement to|announced plans|expected to|pending|rumou?r)\b|(?<!hàng )\bkhông\b|chưa|dự kiến|dự định|kế hoạch|đề xuất|sẽ |tin đồn|dự thảo|thỏa thuận mua|thoả thuận mua',re.I)
SHARES = re.compile(r'\bstake\b|\bshares?\b|\bequity\b|cổ phần|cổ phiếu|phần vốn|\d\s*%',re.I)
ROLE_REJECT = re.compile(r'\bvice\b|\bdeputy\b|\bexecutive chairman\b|\bphó\b|hội đồng sáng lập|hội đồng cố vấn|founding council|advisory board',re.I)

def roles(text):
    return list(dict.fromkeys(rel for rel,pat in ROLE_PATTERNS for match in re.finditer(pat,text,re.I) if role_is_valid(rel,match,text)))

def role_is_valid(relation,match,text):
    before=text[:match.start()];after=text[match.end():]
    if relation not in ('VICE_CHAIRPERSON_OF','DEPUTY_CEO_OF') and re.search(r'\b(?:vice|deputy|phó)(?:\s+thường trực)?\s*$',before,re.I):return False
    if relation in ('DIRECTOR_OF','CFO_OF','COO_OF') and re.search(r'\b(?:tổng|phó)\s*$',before,re.I):return False
    if relation=='CHAIRPERSON_OF' and (re.search(r'\bexecutive\s*$',before,re.I) or re.match(r'\s*(?:hội đồng sáng lập|hội đồng cố vấn|HĐSL|advisory|founding)',after,re.I)):return False
    if relation=='DIRECTOR_OF' and re.match(r'\s*(?:tài chính|vận hành|điều hành|kỹ thuật|nhân sự|kinh doanh|marketing|phòng|ban|trung tâm|bộ phận|chi nhánh)',after,re.I):return False
    return True

def clear_role_context(text,displays=()):
    """Reject unknown names/clauses between a person and a role's organization."""
    residue=text
    for display in displays: residue=residue.replace(display,' ')
    spans=[(m.start(),m.end()) for _,pat in ROLE_PATTERNS for m in re.finditer(pat,residue,re.I)]
    chars=list(residue)
    for start,end in spans:chars[start:end]=' '*(end-start)
    residue=''.join(chars)
    residue=re.sub(r'\b(?:co-founder|founder|chief|executive|general|board|directors|is|was|were|served|serves|as|at|of|the|a|an|former|formerly|current|currently|and|Vietnamese|businessman|businesswoman|entrepreneur|là|kiêm|và|cựu|đồng|sáng|lập|người|nhà|doanh|nhân|hội|quản|trị|thành|viên|nay|hiện|tại|từng|đang|cũng|của|cho|công|ty|tập|đoàn|ngân|hàng|hãng)\b',' ',residue,flags=re.I)
    return not any(c.isalpha() for c in residue)

def attributes(text,kind):
    years=sorted(set(re.findall(r'(?<!\d)(?:19|20)\d{2}(?!\d)',text)))
    past=bool(re.search(r'\b(?:former|previously|was|were|served|until)\b|từng|trước đây|cựu|đã |đến năm',text,re.I))
    status='historical' if past else 'unspecified_at_revision'
    if re.search(r'\bcurrent(?:ly)?\b|hiện (?:nay|tại|là)|đương nhiệm',text,re.I): status='current_as_reported'
    percentages=re.findall(r'\b\d+(?:[.,]\d+)?\s*%',text)
    dates=re.findall(r'(?:ngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4}|(?:19|20)\d{2}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-](?:19|20)\d{2}|\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})',text,re.I)
    return {'temporal_status':'event' if kind=='event' else status,
            'event_year':None,
            'mentioned_years':years, 'date_mentions':dates,'ownership_percent':percentages[0].replace(',','.') if len(percentages)==1 else None}

class Extractor:
    def __init__(self,index):
        self.index=index
        self.candidates=[]
        self.evidence={}
        self.edges={}
        self.neighbors=defaultdict(set)
        self.survey=[]
        self.pilot=set(read_json(ROOT/'data/manifests/pilot-pages.json',[]))
        self.pilot.update(read_json(ROOT/'data/manifests/development-additions.json',{}).get('page_keys',[]))
        self.pilot_entities={eid for (lang,pid),eid in index.page_entity.items() if f'{lang}:{pid}' in self.pilot}

    def propose(self,page,src,rel,dst,raw,method,locator,extra=None,reject=None):
        if not src or not dst or src==dst: return
        source=self.index.entities[src]; target=self.index.entities[dst]
        schema=RELATIONS[rel]
        if source['type'] not in schema['source'] or target['type'] not in schema['target']: return
        text=plain(raw)
        attrs=attributes(text,schema['kind'])
        if rel not in ('OWNS','ACQUIRED_STAKE_IN'): attrs['ownership_percent']=None
        if extra: attrs.update(extra)
        if page.get('historical_observation'):
            attrs['as_of_revision_timestamp']=page['revision_timestamp']
            if attrs['temporal_status']!='historical':attrs['temporal_status']='reported_in_archived_revision'
        reason=reject
        if page.get('historical_observation') and method=='section_list' and rel in ('SUBSIDIARY_OF','MEMBER_COMPANY_OF'):
            if not source['pages'] and not re.search(r'\b(?:công ty|ngân hàng|tổng công ty|tập đoàn|CTCP|TNHH|JSC|company|corporation|limited|ltd|bank|airlines?)\b',source['name'],re.I):
                reason='archived_list_name_needs_corporate_identity'
        if not text: reason='empty_visible_evidence'
        if not (source['in_vietnam_scope'] or target['in_vietnam_scope']): reason='outside_vietnam_one_hop_scope'
        if BLOCK.search(text): reason='negated_or_proposed_or_future'
        if schema['kind']=='event' and not attrs['event_year']: reason='event_date_missing_or_ambiguous'
        if rel=='ACQUIRED' and SHARES.search(text): reason='share_purchase_not_whole_company'
        if rel=='DISMISSED' and re.search(r'resign|từ (?:chức|nhiệm)',text,re.I): reason='resignation_not_dismissal'
        if rel in {name for name,_ in ROLE_PATTERNS} and source.get('death_year'):
            years=[int(y) for y in attrs['mentioned_years']]
            if any(y>source['death_year'] for y in years) or (not years and attrs['temporal_status']!='historical'):
                reason='role_after_death_or_undated_deceased_person'
        for entity in (source,target):
            if entity['type']=='Person' and entity.get('death_year') and attrs.get('event_year') and int(attrs['event_year'])>entity['death_year']:
                reason='event_after_person_death'
        if rel=='FOUNDED' and source.get('death_year') and attrs.get('foundation_date_text'):
            years=re.findall(r'\b(?:1\d{3}|20\d{2})\b',attrs['foundation_date_text'])
            if len(set(years))==1 and int(years[0])>source['death_year']:reason='foundation_after_person_death'
        # A sentence can describe several people/roles. Their attributes must
        # never overwrite one shared evidence record.
        ev_id='ev:'+digest(f'{page["language"]}:{page["revision_id"]}:{locator}:{src}:{rel}:{dst}:{raw}:'+json.dumps(attrs,sort_keys=True,ensure_ascii=False))[:24]
        self.evidence[ev_id]={
            'id':ev_id,'page_id':page['page_id'],'language':page['language'],'title':page['title'],
            'url':page['url'],'revision_url':page['revision_url'],'revision_id':page['revision_id'],
            'retrieved_at':page['retrieved_at'],'locator':locator,'raw_excerpt':raw,'text':text,
            'method':method,'attributes':attrs,
        }
        # State edges collapse across times; observations remain in evidence.
        # Event repetitions count only if an explicit, unambiguous year differs.
        event_key=attrs['event_year'] if schema['kind']=='event' else ''
        edge_id='edge:'+digest('|'.join((src,rel,dst,event_key or '')))[:24]
        candidate={'id':edge_id,'source':src,'target':dst,'type':rel,'evidence_id':ev_id,
                   'method':method,'attributes':attrs,'status':'review' if reason else 'accepted_rule',
                   'reason':reason,'independently_verified':False}
        self.candidates.append(candidate)
        if reason: return
        if edge_id not in self.edges:
            self.edges[edge_id]={'id':edge_id,'source':src,'target':dst,'type':rel,'event_year':event_key or None,
                                 'evidence_ids':[], 'review_status':'accepted_rule_unreviewed','split':'evaluation'}
        edge=self.edges[edge_id]
        if ev_id not in edge['evidence_ids']: edge['evidence_ids'].append(ev_id)
        if f'{page["language"]}:{page["page_id"]}' in self.pilot or self.index.page_entity.get((page['language'],page['page_id'])) in self.pilot_entities: edge['split']='development'

    def request_links(self,page,raw):
        for eid,title,_ in self.index.linked_entities(page['language'],raw):
            # Only names in relational contexts; no external URLs or namespaces.
            if eid is None and ':' not in title and len(title)>2:
                if (page['language'],norm(title)) not in self.index.by_title:
                    self.neighbors[page['language']].add(title)

    def request_literal_name(self,page,text):
        """Lookup hypothesis from source text, never creates an entity by itself."""
        text=re.sub(r'^(?:Mr\.?|Ms\.?|Mrs\.?|Ông|Bà|ông|bà)\s+','',text.strip()).strip(' ,:-')
        words=text.split()
        if 2<=len(words)<=9 and len(text)<=90 and not re.search(r'[\d{}<>%()]',text):
            if all(w[0].isupper() or w in ('of','and','&','và') for w in words):
                if not self.index.resolve(page['language'],text) and (page['language'],norm(text)) not in self.index.by_title:
                    self.neighbors[page['language']].add(text)

    def structured(self,page,subject,box):
        from .structured_mentions import extract_structured_mentions
        extract_structured_mentions(self,page,subject,box)
        fields={norm(str(p.name)):str(p.value).strip() for p in box.params}
        for field,value in fields.items():
            typ=self.index.entities[subject]['type']
            mapping={
                'founder':('FOUNDED',True),'founders':('FOUNDED',True),'người sáng lập':('FOUNDED',True),'sáng lập':('FOUNDED',True),
                'parent':('SUBSIDIARY_OF',False),'parent company':('SUBSIDIARY_OF',False),'công ty mẹ':('SUBSIDIARY_OF',False),
                'subsidiaries':('SUBSIDIARY_OF',True),'subsid':('SUBSIDIARY_OF',True),'công ty con':('SUBSIDIARY_OF',True),
                'owner':('OWNS',True),'owners':('OWNS',True),'chủ sở hữu':('OWNS',True),'sở hữu':('OWNS',True),
            }
            if field in mapping and typ=='Organization':
                self.request_links(page,value)
                rel,reverse=mapping[field]
                for name in re.split(r'\s+(?:and|và)\s+|;|\n|<br\s*/?>',plain(value)):
                    self.request_literal_name(page,re.split(r'\s*[(:]',name)[0])
                for eid,_,_ in self.index.resolved_mentions(page['language'],value):
                    if eid:
                        a,b=(eid,subject) if reverse else (subject,eid)
                        # List percentages cannot safely be assigned to one owner.
                        extra={'ownership_percent':None} if len(self.index.linked_entities(page['language'],value))>1 else None
                        evidence_raw=value
                        locator=f'infobox.{field}'
                        if rel=='FOUNDED':
                            date_field=next((k for k in ('foundation','founded','thành lập','ngày thành lập') if fields.get(k)),None)
                            if date_field:
                                extra=dict(extra or {},foundation_date_text=plain(fields[date_field]))
                                evidence_raw=f'{field} = {value}\n{date_field} = {fields[date_field]}'
                                locator+=f'+{date_field}'
                        reason=None
                        if field in ('parent','parent company','công ty mẹ'):
                            percent=[float(v.replace(',','.')) for v in re.findall(r'(\d+(?:[.,]\d+)?)\s*%',plain(value))]
                            if len(self.index.linked_entities(page['language'],value))>1 or any(v<=50 for v in percent):
                                reason='parent_field_lists_shareholders_without_control'
                        if rel=='OWNS' and re.search(r'\bvia\b|thông qua',plain(value),re.I): reason='indirect_ownership_needs_review'
                        self.propose(page,a,rel,b,evidence_raw,'infobox',locator,extra=extra,reject=reason)
            elif field in ('key people','keypeople','nhân vật chủ chốt','nhân vật chính','người chủ chốt','thành viên chủ chốt','chủ tịch','ceo','tổng giám đốc') and typ=='Organization':
                self.request_links(page,value)
                for segment in re.split(r'<br\s*/?>|\n\s*\*|\n\s*\||;',strip_refs(value),flags=re.I):
                    self.request_literal_name(page,re.split(r'\s*[(–—:]|\s+-\s+',plain(segment))[0])
                    linked=[eid for eid,_,_ in self.index.resolved_mentions(page['language'],segment) if self.index.entities[eid]['type']=='Person']
                    if len(set(linked))==1:
                        clean=clear_role_context(plain(segment),[display for _,_,display in self.index.resolved_mentions(page['language'],segment)])
                        reason='role_field_has_unresolved_context' if not clean else None
                        for rel in roles(plain(segment)+' '+field):
                            self.propose(page,linked[0],rel,subject,segment,'infobox_role',f'infobox.{field}',extra={'role_text':plain(segment)},reject=reason)
            elif field in ('title','chức vụ','office','chức danh','known for','nổi tiếng') and typ=='Person':
                self.request_links(page,value)
                for segment in re.split(r'<br\s*/?>|;|\n',value,flags=re.I):
                    linked=[eid for eid,_,_ in self.index.resolved_mentions(page['language'],segment) if self.index.entities[eid]['type']=='Organization']
                    if len(set(linked))==1:
                        clean=clear_role_context(plain(segment),[display for _,_,display in self.index.resolved_mentions(page['language'],segment)])
                        for rel in roles(plain(segment)):
                            self.propose(page,subject,rel,linked[0],segment,'infobox_role',f'infobox.{field}',extra={'role_text':plain(segment)},reject=None if clean else 'role_field_has_unresolved_context')

    def prose(self,page,subject):
        code=mw.parse(strip_refs(page['wikitext']))
        for template in list(code.filter_templates(recursive=False)):
            try: code.remove(template)
            except ValueError: pass
        raw=str(code)
        # Bibliography/reference sections are never used as evidence.
        raw=re.split(r'\n==\s*(?:References|External links|Bibliography|Tham khảo|Chú thích|Liên kết ngoài)\s*==',raw,flags=re.I)[0]
        tables=re.findall(r'\{\|.*?\|\}',raw,flags=re.S)
        from .tables import extract_table,extract_lists
        from .listings import extract_listings
        listing_tables=extract_listings(self,page,subject,tables,raw.split('\n==')[0])
        cursor=0
        for ti,table in enumerate(tables):
            if ti in listing_tables:continue
            position=raw.find(table,cursor);cursor=position+len(table)
            hierarchy={}
            for heading in re.finditer(r'^(={2,6})\s*(.*?)\s*\1\s*$',raw[:position],re.M):
                level=len(heading[1]);hierarchy={k:v for k,v in hierarchy.items() if k<level};hierarchy[level]=plain(heading[2])
            extract_table(self,page,subject,table,ti,' / '.join(hierarchy.values()))
            for ri,row in enumerate(re.split(r'\n\|-',table)):
                if not roles(plain(row)): continue
                self.request_links(page,row)
                ids=[eid for eid,_,_ in self.index.linked_entities(page['language'],row) if eid and self.index.entities[eid]['type']=='Person']
                if subject and self.index.entities[subject]['type']=='Organization' and len(set(ids))==1:
                    for rel in roles(plain(row)):
                        self.propose(page,ids[0],rel,subject,row,'table_role',f'table.{ti}.row.{ri}',reject='table_context_needs_human_review')
        raw=re.sub(r'\{\|.*?\|\}','',raw,flags=re.S)
        extract_lists(self,page,subject,raw)
        from .text_nlp import extract_text
        extract_text(self,page,subject,raw)
        sentences=re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-ỴĐ\[\d\x27])|\n+',raw)
        relevant=0
        for si,sentence in enumerate(sentences):
            if len(sentence)>1800 or not re.search(r'found|establish|chair|CEO|executive|president|board|subsidiar|parent company|acquir|merg|divest|appoint|dismiss|resign|từ nhiệm|từ chức|owns?|sáng lập|thành lập|chủ tịch|giám đốc|quản trị|công ty con|sở hữu|mua lại|sáp nhập|thoái vốn|bổ nhiệm|miễn nhiệm',sentence,re.I): continue
            relevant+=1
            self.request_links(page,sentence)
            for m in re.finditer(r'(?:acquired (?:original |the company )?|mua lại (?:công ty )?)([A-ZÀ-ỴĐ][^.;,]{3,100})',plain(sentence)):
                name=re.split(r'\s+(?:and|in|for|vào|với|của)\s+',m[1])[0]
                self.request_literal_name(page,name)
            text,mentions=self.index.mark(page['language'],sentence)
            for first,second in zip(mentions,mentions[1:]):
                a,b=first[2],second[2]
                gap=text[first[1]:second[0]].strip()
                if len(gap)>180 or re.search(r'[.!?;]',gap): continue
                at,bt=self.index.entities[a]['type'],self.index.entities[b]['type']
                loc=f'sentence.{si}'
                # A year in an unrelated founding/birth clause is not an event date.
                date_prefix=re.match(r'^\s*(?:In|On|Năm|Vào năm|Ngày|Tháng)\b[^.;]{0,65}?\b((?:19|20)\d{2})\b',text[:first[0]],re.I)
                date_suffix=re.match(r'^\s*(?:in|on|vào(?: năm)?|năm|ngày|tháng)\b[^.;]{0,50}?\b((?:19|20)\d{2})\b',text[second[1]:],re.I)
                event_years={m[1] for m in (date_prefix,date_suffix) if m}
                event_attrs={'event_year':next(iter(event_years)) if len(event_years)==1 else None}
                # Fixed, local relation grammar; entity co-occurrence is never enough.
                if bt=='Organization':
                    if re.fullmatch(r'(?:,?\s*(?:is|was|là|đã|cũng|the|a|an|và|and|co-|người|nhà|một|trong những|of|của)\s*)*(?:founder|co-founder|founded|co-founded|sáng lập|đồng sáng lập|người sáng lập|thành lập)(?:\s+(?:of|the|ra|nên|của|company|công ty|tập đoàn))*\s*',gap,re.I):
                        self.propose(page,a,'FOUNDED',b,sentence,'text_pattern',loc)
                    if at=='Person' and re.match(r'^(?:,?\s*(?:is|was|là|hiện|từng|đang|đã|the|a|an|và|and|founder|co-founder|người|sáng lập)\b\s*)+',gap,re.I):
                        for rel in roles(gap):
                            if re.search(r'(?:of|at|của|tại|cho|tập đoàn|công ty|ngân hàng|hãng)\s*$',gap,re.I) or re.search(r'(?:CEO|chủ tịch|tổng giám đốc)\s*$',gap,re.I):
                                self.propose(page,a,rel,b,sentence,'text_pattern',loc,extra={'role_text':gap},reject=None if clear_role_context(gap) else 'unparsed_role_clause')
                    if at=='Organization' and re.fullmatch(r'(?:is|was|là|hiện là)\s+(?:a |the |một )?(?:wholly[- ]owned )?(?:subsidiary of|công ty con của)\s*(?:the )?',gap,re.I):
                        self.propose(page,a,'SUBSIDIARY_OF',b,sentence,'text_pattern',loc)
                    if re.fullmatch(r'(?:owns?|owned|sở hữu|nắm giữ)\s*(?:a |an )?(?:\d+(?:[.,]\d+)?\s*%\s*)?(?:stake in|of|cổ phần (?:của|tại)|vốn (?:của|tại))?\s*',gap,re.I):
                        self.propose(page,a,'OWNS',b,sentence,'text_pattern',loc)
                    if re.fullmatch(r'(?:đã |also )?(?:acquired|bought|mua|mua lại)\s+(?:a |an )?(?:controlling |initial )?\d+(?:[.,]\d+)?\s*%\s*(?:stake in|share in|of|cổ phần (?:của|tại))\s*',gap,re.I):
                        self.propose(page,a,'ACQUIRED_STAKE_IN',b,sentence,'text_pattern',loc,extra=event_attrs)
                    if at=='Organization' and re.fullmatch(r'(?:successfully |đã |chính thức |hoàn tất |completed (?:the )?)?(?:acquired|acquisition of|bought|mua lại|thâu tóm)(?: original| the company| công ty| tập đoàn)?\s*',gap,re.I):
                        suffix=text[second[1]:]
                        reason='asset_or_division_not_company' if re.match(r"\s*(?:'s|’s|factory|assets|brand|division|business|nhà máy|thương hiệu)",suffix,re.I) else None
                        self.propose(page,a,'ACQUIRED',b,sentence,'text_pattern',loc,reject=reason,extra=event_attrs)
                    if at=='Organization' and re.fullmatch(r'(?:was |đã |được )?(?:officially |chính thức )?(?:merged into|sáp nhập vào)\s*(?:the |công ty |ngân hàng )?',gap,re.I):
                        self.propose(page,a,'MERGED_INTO',b,sentence,'text_pattern',loc,extra=event_attrs)
                    if re.fullmatch(r'(?:đã )?(?:divested (?:its |his |her |a )?(?:\d+(?:[.,]\d+)?% )?(?:stake in|share in|strategic investment in|from)|sold (?:its |his |her )?stake in|thoái (?:toàn bộ )?vốn (?:tại|khỏi)|bán (?:toàn bộ )?cổ phần (?:tại|ở))\s*',gap,re.I):
                        self.propose(page,a,'DIVESTED',b,sentence,'text_pattern',loc,extra=event_attrs)
                    if at=='Person' and re.fullmatch(r'(?:đã )?(?:resigned (?:as (?:CEO|chairman|president) )?from|từ (?:chức|nhiệm) (?:chủ tịch|tổng giám đốc)(?: tại| của)?)\s*',gap,re.I):
                        self.propose(page,a,'RESIGNED_FROM',b,sentence,'text_pattern',loc,extra=event_attrs)
                if at=='Organization' and bt in ('Person','Organization') and re.fullmatch(r'(?:was |được )?(?:founded|established|thành lập|sáng lập)\s+(?:by|bởi)\s*',gap,re.I):
                    self.propose(page,b,'FOUNDED',a,sentence,'text_pattern',loc)
                if at=='Organization' and bt=='Person':
                    suffix=text[second[1]:]
                    for rel,pat in [('APPOINTED',r'(?:đã )?(?:appointed|bổ nhiệm)'),('DISMISSED',r'(?:đã )?(?:dismissed|removed|miễn nhiệm)')]:
                        if re.fullmatch(pat,gap,re.I) and roles(suffix):
                            role_clause=re.split(r'[.;]|\s+(?:in|on|vào năm|năm)\s+(?:19|20)\d{2}',suffix)[0]
                            valid_role=bool(re.match(r'^\s*(?:as(?: the| new)?|làm|giữ chức(?: vụ)?|from (?:his|her|the) (?:role|position) as)\s+',role_clause,re.I)) and clear_role_context(role_clause.replace('new ','').replace('làm ',''))
                            self.propose(page,a,rel,b,sentence,'text_pattern',loc,extra=dict(event_attrs,role_text=role_clause),reject=None if valid_role else 'ambiguous_event_role')
        return len(sentences),relevant,len(tables)

    def has_business_context(self,page):
        # An article about a project, event or office can document a direct
        # business relationship. Keep the article itself outside the graph.
        trigger=re.compile(r'chủ tịch|giám đốc|hội đồng quản trị|sáng lập|cổ đông|cổ phần|công ty con|chairman|chief executive|founder|subsidiary|shareholder',re.I)
        for line in page['wikitext'].splitlines():
            if not trigger.search(line) or '[[' not in line:continue
            for title in re.findall(r'\[\[([^]|#:\n]{2,120})[|\]#]',strip_refs(line)):
                entity=self.index.resolve_link(page['language'],title)
                if entity and self.index.entities[entity]['in_vietnam_scope']:return True
        return False

    def run(self,pages,persist=True):
        source_contexts=[]
        for pi,page in enumerate(pages):
            if persist and pi and pi%1000==0:print(f'Processed {pi}/{len(pages)} pages; {len(self.edges)} pre-identity edges',flush=True)
            eid=self.index.page_entity.get((page['language'],page['page_id']))
            boxes=infoboxes(page)
            before=len(self.candidates)
            source_mode='vietnam_entity' if eid and self.index.entities[eid]['in_vietnam_scope'] else None
            if not eid and norm(page['title']).startswith(('list of ','danh sách ')) and re.search(r'Vietnam|Việt Nam',page['title'],re.I):
                eid=f'context:{page["language"]}:{page["page_id"]}'
                self.index.entities[eid]={'id':eid,'type':'SourceContext','name':page['title'],'in_vietnam_scope':True,'pages':[],'aliases':[]}
                source_contexts.append(eid);source_mode='vietnam_list'
            if not eid and self.has_business_context(page):
                eid=f'context:{page["language"]}:{page["page_id"]}'
                self.index.entities[eid]={'id':eid,'type':'SourceContext','name':page['title'],'in_vietnam_scope':False,'pages':[],'aliases':[]}
                source_contexts.append(eid);source_mode='explicit_vietnam_business_context'
            if eid and not source_mode:
                # Foreign sources are useful only when they explicitly link a
                # Vietnam-scoped entity; every accepted edge still needs such an endpoint.
                if any(linked and self.index.entities[linked]['in_vietnam_scope'] for linked,_,_ in self.index.linked_entities(page['language'],page['wikitext'])):source_mode='foreign_source_with_vietnam_link'
            if eid and source_mode:
                for box in boxes: self.structured(page,eid,box)
                sentences,relevant,tables=self.prose(page,eid)
            else: sentences,relevant,tables=0,0,0
            self.survey.append({'language':page['language'],'page_id':page['page_id'],'title':page['title'],'entity_type':self.index.types[(page['language'],page['page_id'])], 'in_scope':bool(eid and self.index.entities[eid]['in_vietnam_scope']), 'source_mode':source_mode,'infoboxes':len(boxes),'sentences':sentences,'relation_sentences':relevant,'tables':tables,'candidates':len(self.candidates)-before})
        for eid in source_contexts:self.index.entities.pop(eid)
        from .identity import reconcile
        identity=reconcile(self)
        used={e[k] for e in self.edges.values() for k in ('source','target')}
        nodes=[self.index.entities[i] for i in sorted(used)]
        edges=sorted(self.edges.values(),key=lambda x:x['id'])
        for edge in edges:
            obs=[self.evidence[i]['attributes'] for i in edge['evidence_ids']]
            edge['temporal_status']=sorted(set(o['temporal_status'] for o in obs))
            edge['methods']=sorted(set(self.evidence[i]['method'] for i in edge['evidence_ids']))
        folder=ROOT/'data/processed'
        if persist:
            inputs=[]
            for page in self.index.pages:
                revision=ROOT/'data/raw_revisions'/page['language']/f'{page["page_id"]}-{page["revision_id"]}.json'
                if not revision.exists():save_json(revision,page)
                inputs.append({k:page[k] for k in ('language','page_id','title','revision_id','sha256')})
            historical=[{k:p[k] for k in ('language','page_id','title','revision_id','sha256')} for p in pages if p.get('historical_observation')]
            save_json(folder/'input_snapshot.json',{'created_at':now(),'pages':inputs,'historical':historical,'purpose':'Resolver editions and separately dated historical observations'})
            for name,rows in [('nodes',nodes),('edges',edges),('evidence',list(self.evidence.values())),('candidates',self.candidates),('page_survey',self.survey)]: write_jsonl(folder/f'{name}.jsonl',rows)
            save_json(folder/'neighbor_requests.json',{k:sorted(v) for k,v in self.neighbors.items()})
            save_json(folder/'entity_merges.json',self.index.merge_log)
            save_json(folder/'mention_identity_audit.json',identity)
            save_json(folder/'schema.json',RELATIONS)
        distinct_pages={(p['language'],p['page_id']) for p in pages}
        stats={'generated_at':now(),'pages':len(distinct_pages),'pages_by_language':dict(Counter(lang for lang,pid in distinct_pages)),'source_revisions':len(pages),
               'typed_entities_before_edge_filter':len(self.index.entities),'cross_language_merges':len(self.index.merge_log),
               'source_modes':dict(Counter(s['source_mode'] for s in self.survey if s['source_mode'])),
               'accepted_nodes':len(nodes),'nodes_by_type':dict(Counter(n['type'] for n in nodes)),
               'accepted_edges':len(edges),'relation_types':len(set(e['type'] for e in edges)),
               'edges_by_type':dict(Counter(e['type'] for e in edges)),
               'edges_with_text_evidence':sum(any(m.startswith('text_') for m in e['methods']) for e in edges),
               'edges_with_table_evidence':sum('table_header' in e['methods'] for e in edges),
               'edges_with_list_evidence':sum('section_list' in e['methods'] for e in edges),
               'nodes_without_own_article':sum(not n['pages'] for n in nodes),
               'mention_identity_merges':len(identity['merges']),
               'identity_quarantined_edges':identity['quarantined_edges'],
               'candidate_observations':len(self.candidates),'review_observations':sum(c['status']=='review' for c in self.candidates),
               'review_reasons':dict(Counter(c['reason'] for c in self.candidates if c['reason'])),
               'evidence_records':len(self.evidence),'development_edges':sum(e['split']=='development' for e in edges),
               'evaluation_edges':sum(e['split']=='evaluation' for e in edges),
               'precision_independent':None,'precision_status':'chưa xác nhận Precision độc lập',
               'targets':{'nodes_2000':len(nodes)>=2000,'edges_5000':len(edges)>=5000,'types_10':len(set(e['type'] for e in edges))>=10,'precision_gt_90':None}}
        if persist:save_json(ROOT/'results/metrics.json',stats)
        return stats

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--pilot',action='store_true'); args=parser.parse_args()
    pages=load_pages()
    index=EntityIndex(pages)
    resolver_pages=len(pages)
    if args.pilot:
        keys=set(read_json(ROOT/'data/manifests/pilot-pages.json',[]))
        pages=[p for p in pages if f'{p["language"]}:{p["page_id"]}' in keys]
    stats=Extractor(index).run(pages)
    stats['resolver_pages']=resolver_pages
    if args.pilot: save_json(ROOT/'results/pilot_resolved_metrics.json',stats)
    import json
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
