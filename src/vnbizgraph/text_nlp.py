"""Local syntactic relation extraction with conservative article coreference.

Every accepted relation has a predicate and typed slots. Article context is
used only for explicit leadership headings or unambiguous subject pronouns.
"""
import re
from .entities import plain, norm
from .mentions import resolve_mention, valid_name, ORG_WORDS

CONNECTOR=r'(?:,|\(|\)|-|–|—|:|is|was|has been|became|là|hiện là|hiện|nguyên|cựu|từng là|từng|đang là|đang|được bổ nhiệm(?: làm| giữ chức)?|was appointed(?: as)?|giữ chức(?: vụ)?|giữ (?:vai trò|cương vị)(?: là)?|đảm nhiệm(?: vị trí| chức vụ)?|served as|serves as|the|as|former|current|currently)'

def role_connector(text):
    """A person-to-role connector; passive appointment supplies a state only."""
    from .extract import clear_role_context
    text=re.sub(r'\b(?:was appointed(?: as)?|has been appointed(?: as)?|became|(?:chính thức )?trở thành|được bổ nhiệm(?: làm| giữ chức)?|giữ (?:vai trò|cương vị)(?: là)?|chính thức đảm nhiệm(?: vị trí| chức vụ)?)\b',' ',text,flags=re.I)
    return clear_role_context(text)

def career_prefix(text,section):
    """Only date-led career bullets can omit the biography subject."""
    if not re.search(r'sự nghiệp|quá trình công tác|chức vụ|career|professional',section,re.I):return False
    if re.search(r'gia đình|đời tư|family|personal',section,re.I):return False
    return bool(re.fullmatch(r'\s*[*#]+\s*(?:(?:từ|năm|tháng|ngày|in|from)\s*)?(?:\d{1,4}[./\s–—:-]*)+(?:(?:đến|to|until)\s*(?:nay|present|\d{4}))?\s*[:–—-]?\s*',text,re.I))

def strip_connectors(text):
    previous=None
    while previous!=text:
        previous=text
        text=re.sub(r'(?<!\w)(?:'+CONNECTOR+r')\s*$','',text,flags=re.I).rstrip()
    return text

def name_before_role(prefix):
    text=strip_connectors(prefix)
    text=re.sub(r'^\s*(?:Hiện|Nay|Currently|Today)\s+','',text)
    words=list(re.finditer(r"[^\W\d_][\w’'\-]*",text,re.UNICODE))
    if not words or text[words[-1].end():].strip(' ,:()–—-'):return None
    suffix=[]
    for word in reversed(words):
        if not word[0][0].isupper() or word[0].casefold() in ('ông','bà','mr','mrs','ms','dr'):break
        if suffix and text[word.end():suffix[-1].start()].strip():break
        suffix.append(word)
        if len(suffix)>=7:break
    if len(suffix)<2:return None
    before=text[:suffix[-1].start()]
    # A country or company-name suffix in a biography is not a new person.
    if before.strip() and not re.search(r'(?:[,;:–—\-(*#]|\b(?:and|và|ông|bà|Mr\.?|Mrs\.?|Ms\.?))\s*$',before,re.I):return None
    name=text[suffix[-1].start():suffix[0].end()]
    if len(suffix)==2 and not name.isascii() and not re.search(r'\b(?:ông|bà)\s*$',before,re.I):return None
    return name

def context_mentions(ex,page,subject,text,mentions):
    """Reuse only source-qualified mention names, not global fuzzy matches."""
    occupied=[(a,b) for a,b,_ in mentions]
    local=getattr(ex.index,'mention_aliases_by_anchor',{}).get(subject,{})
    for alias,ids in sorted(local.items(),key=lambda pair:len(pair[0]),reverse=True):
        if len(ids)!=1:continue
        eid=next(iter(ids))
        for match in re.finditer(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',text,re.I):
            if any(a<match.end() and match.start()<b for a,b in occupied):continue
            continuation=re.match(r'^(?:\s+|\s*[-–—]\s*)([^\W\d_][\w\'-]*)',text[match.end():],re.UNICODE)
            if continuation and continuation[1][0].isupper() and continuation[1].casefold() not in {'ceo','chairman','chairperson','president','chủ','tổng','là'}:continue
            mentions.append((match.start(),match.end(),eid));occupied.append((match.start(),match.end()))
    return sorted(mentions)

def explicit_role_list(ex,page,subject,text,mentions,role_end,locator):
    """Resolve a semicolon list explicitly introduced by 'of:'/'của:'."""
    tail=text[role_end:]
    lead=re.match(r'^\s*(?:(?:of|at|của|tại)\b\s*:|:)\s*',tail,re.I)
    if not lead or ';' not in tail:return []
    result=[];base=role_end+lead.end()
    for match in re.finditer(r'[^;]+',text[base:]):
        start,end=base+match.start(),base+match.end()
        contained=[m for m in mentions if start<=m[0] and m[1]<=end and ex.index.entities[m[2]]['type']=='Organization']
        org=None
        if len(contained)==1:
            a,b,eid=contained[0]
            residue=text[start:a]+text[b:end]
            residue=re.sub(r'\([^)]*\)','',residue)
            residue=re.sub(r'\b(?:'+ORG_WORDS+r')\b','',residue,flags=re.I)
            if not any(c.isalpha() for c in residue):org=eid
        elif not contained:
            org=resolve_mention(ex.index,page,match[0].strip().rstrip('.'),'Organization',subject,locator,typed_slot=False)
        if org and org not in result:result.append(org)
    return result

def extract_text(ex,page,subject,raw):
    from .extract import roles,clear_role_context,role_is_valid,attributes
    from .schema import ROLE_PATTERNS
    subject_type=ex.index.entities[subject]['type']
    hierarchy={};antecedent={'Person':subject if subject_type=='Person' else None,'Organization':subject if subject_type=='Organization' else None}
    antecedent_evidence={subject_type:'Article title: '+page['title']}
    previous_sentence=''
    si=0
    for line in raw.splitlines():
        heading=re.match(r'^(={2,6})\s*(.*?)\s*\1\s*$',line)
        if heading:
            level=len(heading[1]);hierarchy={k:v for k,v in hierarchy.items() if k<level};hierarchy[level]=plain(heading[2])
            antecedent={'Person':subject if subject_type=='Person' else None,'Organization':subject if subject_type=='Organization' else None}
            antecedent_evidence={subject_type:'Article title: '+page['title']}
            previous_sentence=''
            continue
        if line.lstrip().startswith(('|','!','[[Thể loại:','[[Category:')):continue
        section=' / '.join(hierarchy.values())
        for sentence in re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-ỴĐ\[\d\x27])',line):
            si+=1
            text,mentions=ex.index.mark(page['language'],sentence)
            text=text.strip();mentions=context_mentions(ex,page,subject,text,mentions)
            if not text or len(text)>2300:continue
            loc=f'text_nlp.sentence.{si}'
            context={'section_context':section,'article_subject':subject}
            if subject_type=='Organization':
                # Reverse copular order in company descriptions: "The [role]
                # is [person]". The role must occupy the entire subject slot.
                visible=plain(sentence).strip().rstrip('.')
                reverse=re.fullmatch(r'(.{2,85}?)\s+(?:(?:hiện nay|hiện tại|hiện|trước đây|currently|formerly)\s+)?(?:là|is|was)\s+(.{3,85})',visible,re.I)
                if reverse:
                    role_label=re.sub(r'^(?:the|our)\s+','',reverse[1],flags=re.I)
                    if roles(role_label) and clear_role_context(role_label):
                        named=resolve_mention(ex.index,page,reverse[2],'Person',subject,loc,typed_slot=True)
                        for relation in roles(role_label):
                            ex.propose(page,named,relation,subject,sentence,'text_role_copula',loc,extra=dict(context,role_text=role_label))
                owned=re.fullmatch(r'(.{2,110}?)\s+(?:sở hữu|có)\s+(?:\d+\s+|các\s+)?công ty con\b([^:;.!?]{0,80}?)(?:bao gồm|gồm|:)\s*(.+)',visible,re.I)
                if owned and not re.search(r'liên kết|liên doanh|gián tiếp',owned[2],re.I):
                    parent=ex.index.resolve(page['language'],owned[1])
                    if parent==subject:
                        chunks=re.split(r'\s*[,;]\s*(?:và\s+)?|\s+và\s+(?=(?:công ty|ngân hàng|tổng công ty|CTCP|tập đoàn)\b)',owned[3],flags=re.I)
                        for chunk in chunks:
                            if not re.match(r'^(?:công ty|ngân hàng|tổng công ty|CTCP|tập đoàn)\b',chunk,re.I):continue
                            child=resolve_mention(ex.index,page,chunk,'Organization',subject,loc,typed_slot=True)
                            ex.propose(page,child,'SUBSIDIARY_OF',parent,sentence,'text_subsidiary_enumeration',loc,extra=dict(context,listed_name=chunk))
            # Resolve a sentence-initial personal/company pronoun only if the
            # previous sentence had one unambiguous entity of that type.
            calendar=r'(?:\d{1,4}(?:st|nd|rd|th)?|tháng|năm|January|February|March|April|May|June|July|August|September|October|November|December)'
            lead=re.match(r'^\s*[*#]*\s*(?:(?:In|On|Năm|Vào năm|Ngày|Tháng)\s+'+calendar+r'(?:[\s./-]+'+calendar+r'){0,5}\s*[:,]?\s*)?(ông|bà|he|she|công ty|tập đoàn|hãng|the company|the group|the airline)\b',text,re.I)
            if lead:
                typ='Person' if lead[1].casefold() in ('ông','bà','he','she') else 'Organization'
                eid=antecedent.get(typ)
                # "Ông Nguyễn ..." is a named subject, not a bare pronoun.
                following=text[lead.end():].lstrip()
                if eid and not (typ=='Person' and following and following[0].isupper()):
                    mentions.append((lead.start(1),lead.end(1),eid));mentions.sort()
                    context.update(coreference='previous_unique_typed_antecedent',antecedent_text=antecedent_evidence.get(typ,''))
            # Leadership predicates, including appositive "Name - former CEO".
            role_spans=sorted([(m.start(),-len(m[0]),rel,m) for rel,pat in ROLE_PATTERNS for m in re.finditer(pat,text,re.I)],key=lambda v:v[:2])
            previous_role=None
            for _,__,relation,role in role_spans:
                if not role_is_valid(relation,role,text):continue
                role_context=dict(context)
                person=None
                role_prefix=''
                before=[m for m in mentions if m[1]<=role.start() and ex.index.entities[m[2]]['type']=='Person']
                if before:
                    last=before[-1];gap=text[last[1]:role.start()]
                    # Birth-date parentheses are metadata, never another role.
                    gap=re.sub(r'\((?:sinh|born|sinh ngày)[^()]{0,100}\)','',gap,flags=re.I)
                    gap=re.sub(r'\b(?:Việt Nam|người Việt|người Mỹ gốc Việt|Vietnamese-American|Vietnamese|American|nguyên|giữ chức(?: vụ)?|đảm nhiệm(?: vị trí| chức vụ)?)\b','',gap,flags=re.I)
                    if len(gap)<180 and role_connector(gap):person=last[2];role_prefix=text[last[1]:role.start()]
                if not person and previous_role and previous_role['target_end']<=role.start():
                    gap=text[previous_role['target_end']:role.start()]
                    if re.fullmatch(r'\s*[,;]?\s*(?:(?:và|kiêm|and|also|đồng thời|nguyên|cựu|former|currently|hiện|từng|là)\s*)*',gap,re.I):
                        person=previous_role['person'];role_prefix=gap
                        role_context['coordinated_role_subject']=person
                if not person and subject_type=='Person' and re.match(r'^\s*[*#]',sentence) and career_prefix('* '+text[:role.start()].lstrip('*# '),section):
                    person=subject;role_prefix=text[:role.start()]
                    role_context['implicit_subject']='article_person_in_dated_career_list'
                if not person:
                    name=name_before_role(text[:role.start()])
                    if name:
                        person=resolve_mention(ex.index,page,name,'Person',subject,loc,typed_slot=True)
                        pos=text[:role.start()].rfind(name)
                        role_prefix=text[pos+len(name):role.start()] if pos>=0 else ''
                if not person:continue
                listed=explicit_role_list(ex,page,subject,text,mentions,role.end(),loc)
                if listed:
                    temporal=attributes(role_prefix+role[0],'state')['temporal_status']
                    if re.search(r'\bnguyên\b',role_prefix,re.I):temporal='historical'
                    for target in listed:
                        ex.propose(page,person,relation,target,sentence,'text_coordinated_role_list',loc,extra=dict(role_context,role_text=role[0],temporal_status=temporal,role_target_list=True))
                    continue
                org=None
                target_end=role.end()
                after=[m for m in mentions if m[0]>=role.end() and ex.index.entities[m[2]]['type']=='Organization']
                if after:
                    first=after[0];gap=text[role.end():first[0]]
                    if len(gap)<100 and clear_role_context(gap):org=first[2];target_end=first[1]
                tail=text[role.end():]
                if not org and re.match(r'\s*(?:công ty (?:TNHH|cổ phần|trách nhiệm hữu hạn)|CTCP)\b',tail,re.I):
                    # A short wiki alias can occupy part of a longer legal
                    # name. Recover the full visible role complement.
                    visible=plain(sentence)
                    matches=list(re.finditer(re.escape(role[0]),visible,re.I))
                    if len(matches)==1:
                        complement=re.split(r'[,;.!?]|\s+(?:thuộc|từ|đến|vào|trong|với|kiêm|năm|do|có|đã)\b',visible[matches[0].end():],maxsplit=1,flags=re.I)[0].strip()
                        if re.fullmatch(r'(?:công ty (?:TNHH|cổ phần|trách nhiệm hữu hạn)|CTCP)\s+[\w -]{2,90}',complement,re.I):
                            org=resolve_mention(ex.index,page,complement,'Organization',subject,loc,typed_slot=True)
                if not org:
                    tail_name=re.sub(r'^\s*(?:of|at|của|tại)\b\s*:?\s*','',tail,flags=re.I)
                    tail_name=re.split(r'[,;.!?]|\s+(?:từ|đến|hoạt động|toàn cầu|since|until|in|vào năm|năm)\b',tail_name)[0].strip()
                    if valid_name(tail_name,'Organization',typed_slot=True):
                        org=resolve_mention(ex.index,page,tail_name,'Organization',subject,loc,typed_slot=True)
                        if org:target_end=role.end()+tail.find(tail_name)+len(tail_name)
                # Article company is explicit in a leadership section or
                # "CEO of the company"; never assume this for arbitrary prose.
                if not org and subject_type=='Organization':
                    implicit=bool(re.match(r'^\s*(?:(?:of|của)\s+)?(?:the company|công ty|hãng|tập đoàn)\b(?:\s*[,.;:]|\s*$)',tail,re.I))
                    leadership=bool(re.search(r'lãnh đạo|quản trị|ban (?:tổng )?giám đốc|ban điều hành|board|leadership|management|executive',section,re.I))
                    clean_tail=bool(re.match(r'^\s*(?:[,.);:]|$)',tail))
                    if implicit or (leadership and clean_tail):org=subject;role_context['implicit_target']='article_company_in_leadership_context'
                if org:
                    local_prefix=re.split(r'\b(?:and|và|kiêm)\b',role_prefix,flags=re.I)[-1]
                    temporal=attributes(local_prefix+role[0],'state')['temporal_status']
                    if re.search(r'\bnguyên\b',local_prefix,re.I):temporal='historical'
                    if role_context.get('implicit_subject')=='article_person_in_dated_career_list' and re.search(r'(?:19|20)\d{2}\s*[-–—]\s*(?:19|20)\d{2}',role_prefix):temporal='historical'
                    ex.propose(page,person,relation,org,sentence,'text_role_span',loc,extra=dict(role_context,role_text=role[0],temporal_status=temporal))
                    previous_role={'person':person,'target_end':target_end}
            # Source-bound org names in explicit founding predicates.
            for found in re.finditer(r'\b(?:đồng sáng lập|sáng lập|thành lập|founded|co-founded|established)\s+(?:ra\s+)?',text,re.I):
                before=[m for m in mentions if m[1]<=found.start()]
                source=None
                if before:
                    last=before[-1];gap=text[last[1]:found.start()].strip()
                    if re.fullmatch(r'(?:(?:đã|cùng|also|then|later|và|and)\s*)*',gap,re.I):source=last[2]
                # Year-led history bullet explicitly omits the article subject.
                implicit_history=subject_type=='Organization' and bool(re.search(r'lịch sử|history',section,re.I)) and bool(re.fullmatch(r'\s*[*#]*\s*(?:(?:Năm|Tháng|Ngày|In)\b[\d\s/,:–-]{1,45})?',text[:found.start()],re.I))
                if not source and implicit_history:source=subject
                if not source:continue
                after=[m for m in mentions if m[0]>=found.end() and ex.index.entities[m[2]]['type']=='Organization']
                target=None
                if after and not text[found.end():after[0][0]].strip():target=after[0][2]
                if not target:
                    name=re.split(r'[,;.]|\s+(?:có|với|tại|vào|năm|hoạt động|theo|từ|đến|with|in|based|which)\b',text[found.end():],maxsplit=1,flags=re.I)[0].strip()
                    if re.match(r'^(?:'+ORG_WORDS+r')\b',name,re.I):target=resolve_mention(ex.index,page,name,'Organization',subject,loc,typed_slot=False,scope=source==subject and subject_type=='Organization' and ex.index.entities[subject]['in_vietnam_scope'])
                if target:ex.propose(page,source,'FOUNDED',target,sentence,'text_founding_span',loc,extra=dict(context,implicit_subject='article_history' if implicit_history else None))
            from .events import extract_events
            extract_events(ex,page,subject,text,mentions,sentence,loc,context,previous_sentence)
            # Update discourse only from explicit mentions, not newly guessed names.
            for typ in ('Person','Organization'):
                ids={eid for a,b,eid in mentions if ex.index.entities[eid]['type']==typ}
                if ids:
                    antecedent[typ]=next(iter(ids)) if len(ids)==1 else None
                    antecedent_evidence[typ]=sentence
            previous_sentence=sentence
