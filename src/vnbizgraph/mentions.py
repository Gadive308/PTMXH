"""Source-bound named entities that do not need a Wikipedia article of their own.

Names are accepted only in typed relation slots, never from co-occurrence.
Unknown people remain qualified by the source's canonical subject. A separate
identity audit detects same-name entities in different contexts before counting.
"""
import re
import mwparserfromhell as mw
from .entities import norm, plain, strip_refs
from .storage import digest

ORG_WORDS=r'công ty|tổng công ty|tập đoàn|ngân hàng|hãng hàng không|doanh nghiệp|CTCP|TNHH|corporation|company|limited|ltd\.?|inc\.?|group|bank|airlines?|holdings?|Pte\.?'
BAD_NAMES=re.compile(r'^(?:công ty|công ty con|công ty cổ phần|tập đoàn|doanh nghiệp|ngân hàng|company|subsidiary|corporation|group|unknown|none|n/?a|không|chính phủ|nhà nước|government|state|tư nhân|cá nhân|public|private|cổ đông|shareholders?|các cổ đông|gia đình|family)$',re.I)
BAD_ORG=re.compile(r'^(?:bộ |ủy ban|uỷ ban|chính phủ|nhà nước|đảng |quân đội|hội đồng|ban |sở |cục |tổng cục|vụ |đài |trung tâm|nhà hát|bệnh viện|khách sạn|sân bay|ministry|government|people.s committee|university|trường |nhà máy|factory|chi nhánh|branch|văn phòng|office|cửa hàng|showroom|dự án|project|thương hiệu|brand)',re.I)

def name_key(name):
    # Punctuation/case and legal-form spelling, never accents or token order.
    name=norm(name).replace('–','-').replace('—','-')
    name=re.sub(r'\btrách nhiệm hữu hạn\b','tnhh',name)
    name=re.sub(r'\bcổ phần\b','cp',name)
    name=re.sub(r'\btmcp\b','thương mại cp',name)
    name=re.sub(r'\bmột thành viên\b','mtv',name)
    name=re.sub(r'^ctcp\s+','công ty cp ',name)
    return re.sub(r'\s*([.,-])\s*',r'\1',name).strip()

def clean_name(raw):
    value=re.sub(r"'{2,5}",'',plain(raw)).strip(' \t\n*#:;–—-.|\"')
    value=re.sub(r'^\d+[.)]\s*','',value)
    value=re.sub(r'^(?:ông|bà|Mr\.?|Mrs\.?|Ms\.?|Dr\.?)\s+','',value,flags=re.I)
    value=re.sub(r'^(?:(?:Senior )?Colonel|Lieutenant General|Major General|General|Đại tá|Thượng tá|Trung tướng|Thiếu tướng|Tiến sĩ|TS\.)\s+','',value,flags=re.I)
    value=re.sub(r'\s*\((?:\d[^)]*|nay|cũ|former)\)\s*$','',value,flags=re.I)
    # Parenthetical percentages and industry descriptions are not a legal name.
    value=re.sub(r'\s*\([^)]*\)\s*$','',value)
    return value.strip()

def valid_name(name,expected,typed_slot=False):
    if not 3<=len(name)<=180 or BAD_NAMES.fullmatch(name):return False
    if re.search(r'ENTITYwpZ|UNKNOWNLINK|context:|mention:',name):return False
    if re.search(r'https?://|[{}<>\n;=|]|\b(?:và|and|hoặc|or|là|was|is|đã|được|sở hữu|thành lập|kiêm|gồm|bao gồm|hoạt động|theo mô hình|từ cuối|đến đầu)\b',name,re.I):return False
    if expected=='Person':
        if re.search(ORG_WORDS+r'|chủ tịch|giám đốc|hội đồng|board|director|CEO|founder|president|chair|đại diện|cổ đông|family|gia đình|tiến sĩ|general|government|ministry|committee|council|army|navy|chính phủ|ủy ban|uỷ ban',name,re.I):return False
        if re.search(r'[\d%()/:,]',name):return False
        tokens=name.replace('-',' ').split()
        return 2<=len(tokens)<=7 and all(t[0].isupper() or t in ('de','van','von','bin','al') for t in tokens) and sum(c.isalpha() for c in name)>4
    if BAD_ORG.search(name) or re.search(r'\d\s*%|\b(?:tỷ|triệu|billion|million|university|school|award|awards|center|centre)\b|^trung tâm|^viện ',name,re.I):return False
    if not any(c.isupper() for c in name):return False
    if not typed_slot and not re.search(ORG_WORDS,name,re.I):return False
    return len(name.split())<=28

def resolve_mention(index,page,raw,expected,anchor,locator,typed_slot=False,scope=False):
    """Resolve an entire typed slot; preserve its explicit name and provenance."""
    name=clean_name(raw)
    # A single identity link is useful, but an airport/company piped mismatch
    # is not identity evidence. Prefer the displayed corporate name in that case.
    links=index.linked_entities(page['language'],raw)
    direct=index.resolve(page['language'],name)
    if direct and index.entities[direct]['type']!=expected:return None
    if direct and index.entities[direct]['type']==expected:
        if (page['language'],norm(name)) not in index.ambiguous_names:return direct
        return None
    if len(links)==1 and links[0][0] and index.entities[links[0][0]]['type']==expected:
        if name==links[0][2]:return links[0][0]
    if not valid_name(name,expected,typed_slot):return None
    # Do not create a second identity for a known ambiguous/disallowed page.
    if (page['language'],norm(name)) in index.ambiguous_names:return None
    known=index.by_title.get((page['language'],norm(name)))
    if known and index.types[(known['language'],known['page_id'])]!=expected:return None
    key=name_key(name)
    lookup=getattr(index,'mention_lookup',None)
    if lookup is None:
        index.mention_lookup={}
        index.exact_name_lookup={}
        for eid,entity in index.entities.items():
            for alias in entity['aliases']:
                index.exact_name_lookup.setdefault((entity['type'],name_key(alias)),set()).add(eid)
        lookup=index.mention_lookup
    candidates=index.exact_name_lookup.get((expected,key),set())
    other_type='Organization' if expected=='Person' else 'Person'
    if index.exact_name_lookup.get((other_type,key)):return None
    if len(candidates)==1:
        return next(iter(candidates))
    if len(candidates)>1:return None
    # Organizations with the exact full name merge across source articles;
    # people without a page retain employer/source qualification.
    identity_anchor=anchor if expected=='Person' else 'exact_corporate_name'
    identity=(expected,identity_anchor,key)
    eid=lookup.get(identity)
    if not eid:
        eid='mention:'+digest('|'.join(identity))[:24]
        lookup[identity]=eid
        index.entities[eid]={'id':eid,'name':name,'type':expected,'aliases':[name],
            'in_vietnam_scope':bool(scope),'pages':[],'death_year':None,
            'identity_method':'source_typed_name','identity_status':'context_qualified' if expected=='Person' else 'exact_name_unlinked',
            'identity_anchor':identity_anchor,'normalized_name':key,'mentions':[]}
    entity=index.entities[eid]
    if scope:entity['in_vietnam_scope']=True
    if name not in entity['aliases']:entity['aliases'].append(name)
    observation={'language':page['language'],'page_id':page['page_id'],'revision_id':page['revision_id'],
                 'revision_url':page['revision_url'],'name_in_source':name,'locator':locator,'anchor':anchor,
                 'type_basis':f'{expected} relation slot'}
    if observation not in entity['mentions']:entity['mentions'].append(observation)
    if not hasattr(index,'mention_aliases_by_anchor'):index.mention_aliases_by_anchor={}
    local=index.mention_aliases_by_anchor.setdefault(anchor,{})
    for alias in entity['aliases']:local.setdefault(alias,set()).add(eid)
    return eid

def split_names(raw):
    # Preserve list separators before markup stripping.
    value=strip_refs(raw)
    code=mw.parse(value)
    for template in list(code.filter_templates()):
        if norm(str(template.name)) in ('ubl','unbulleted list','hlist','plainlist','plain list','flatlist'):
            code.replace(template,'\n'.join(str(p.value) for p in template.params if str(p.name).strip().isdigit()))
    value=str(code)
    return [x.strip(' *#\n\t') for x in re.split(r'<br\s*/?>|\n\s*[*#]|\n|;',value,flags=re.I) if x.strip(' *#\n\t')]
