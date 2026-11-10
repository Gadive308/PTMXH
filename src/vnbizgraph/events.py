"""Dated event grammars and explicit ownership; no implied ownership edges."""
import re
from .entities import plain
from .mentions import resolve_mention,ORG_WORDS

def anchored_year(text,start,end,previous='',section=''):
    prefix=text[:start].lstrip(' *#')
    lead=re.match(r'^(?:(?:In|On|Năm|Vào năm|Ngày|Tháng|Trong tháng|Đầu năm|Cuối năm)\b[^.;]{0,95}?|)((?:19|20)\d{2})\b',prefix,re.I)
    tail=re.match(r'^\s*(?:in|on|vào(?: năm)?|năm|ngày|tháng)\b[^.;]{0,50}?\b((?:19|20)\d{2})\b',text[end:],re.I)
    years={m[1] for m in (lead,tail) if m}
    if len(years)==1:return next(iter(years)),None
    if years:return None,None
    # A heading year is safe only for an explicitly dated day/month sentence.
    if re.match(r'^(?:Ngày|Tháng|Đầu tháng|Cuối tháng)\s+\d',prefix,re.I):
        values=set(re.findall(r'\b(?:19|20)\d{2}\b',section))
        if len(values)==1:return next(iter(values)),'section: '+section
        values=set(re.findall(r'\b(?:19|20)\d{2}\b',previous))
        if len(values)==1:return next(iter(values)),'previous_sentence: '+previous
    return None,None

def extract_events(ex,page,subject,text,mentions,raw,loc,context,previous):
    from .extract import roles,clear_role_context
    mentions=list(mentions)
    # Named people in the direct object of an appointment/dismissal verb.
    for verb in re.finditer(r'\b(?:appointed|bổ nhiệm|dismissed|miễn nhiệm)\s+(?:ông\s+|bà\s+)?',text,re.I):
        rest=text[verb.end():]
        match=re.match(r'(.{3,80}?)\s+(?:as|làm|giữ chức(?: vụ)?|from (?:his|her|the) (?:role|position) as)\s+',rest,re.I)
        if match:
            person=resolve_mention(ex.index,page,match[1],'Person',subject,loc,typed_slot=True)
            if person and not any(a<verb.end()+match.end(1) and verb.end()<b for a,b,_ in mentions):
                mentions.append((verb.end(),verb.end()+match.end(1),person))
    # A company's own board can act for it, with the article subject recorded.
    if ex.index.entities[subject]['type']=='Organization':
        board=re.search(r'\b(?:the board|hội đồng quản trị|HĐQT)(?: của công ty)?\s+(?=(?:đã )?(?:appointed|bổ nhiệm|miễn nhiệm|dismissed))',text,re.I)
        if board and not any(a<board.end() and board.start()<b for a,b,_ in mentions):
            mentions.append((board.start(),board.end(),subject));context=dict(context,actor_context='article_company_board')
    mentions.sort()
    for first,second in zip(mentions,mentions[1:]):
        a,b=first[2],second[2]
        if a==b:continue
        at,bt=ex.index.entities[a]['type'],ex.index.entities[b]['type']
        gap=text[first[1]:second[0]].strip()
        if len(gap)>200 or re.search(r'[!?;]',gap):continue
        year,basis=anchored_year(text,first[0],second[1],previous,context.get('section_context',''))
        attrs=dict(context,event_year=year)
        if basis:attrs['date_context']=basis
        if bt=='Organization':
            if re.fullmatch(r'(?:(?:đã|also|successfully)\s+)?(?:acquired|bought|mua lại|mua)\s+(?:a |an |the )?(?:controlling |initial |additional )?(?:\d+(?:[.,]\d+)?\s*%\s*(?:(?:of|stake in|share in)|(?:số )?(?:cổ phần|cổ phiếu|vốn)(?: (?:của|tại))?)|(?:controlling|majority|minority) stake in)\s*',gap,re.I):
                ex.propose(page,a,'ACQUIRED_STAKE_IN',b,raw,'text_event_span',loc,extra=attrs)
            if at=='Organization' and re.fullmatch(r'(?:(?:đã|chính thức|also|successfully|completed the)\s+)*(?:acquired|bought|acquisition of|mua lại|thâu tóm)(?: original| the company| công ty| tập đoàn)?\s*',gap,re.I):
                asset=re.match(r"\s*(?:'s|’s|factory|assets|brand|division|business|nhà máy|thương hiệu)",text[second[1]:],re.I)
                ex.propose(page,a,'ACQUIRED',b,raw,'text_event_span',loc,extra=attrs,reject='asset_or_division_not_company' if asset else None)
            if at=='Organization' and re.fullmatch(r'(?:(?:was|đã|được|chính thức|officially)\s+)*(?:merged into|sáp nhập vào)\s*(?:the |công ty |ngân hàng )?',gap,re.I):
                ex.propose(page,a,'MERGED_INTO',b,raw,'text_event_span',loc,extra=attrs)
            if at=='Organization' and re.fullmatch(r'(?:(?:đã|chính thức)\s+)*nhận sáp nhập\s*',gap,re.I):
                ex.propose(page,b,'MERGED_INTO',a,raw,'text_event_span',loc,extra=attrs)
            if re.fullmatch(r'(?:(?:đã|also)\s+)?(?:thoái (?:toàn bộ |hoàn toàn )?vốn(?: hoàn toàn)? (?:tại|khỏi)|rút (?:toàn bộ )?vốn (?:tại|khỏi)|bán (?:toàn bộ )?cổ phần (?:tại|ở)|divested (?:its |his |her |a )?(?:\d+(?:[.,]\d+)?% )?(?:stake in|share in|strategic investment in|from)|sold (?:its |his |her )?stake in)\s*',gap,re.I):
                ex.propose(page,a,'DIVESTED',b,raw,'text_event_span',loc,extra=attrs)
            if at=='Person' and re.fullmatch(r'(?:(?:đã|xin)\s+)*(?:resigned (?:as (?:CEO|chairman|president) )?(?:from|of)|từ (?:chức|nhiệm) (?:chức(?: danh)? )?(?:chủ tịch(?: HĐQT)?|tổng giám đốc)(?: tại| của)?)\s*',gap,re.I):
                ex.propose(page,a,'RESIGNED_FROM',b,raw,'text_event_span',loc,extra=attrs)
            if re.fullmatch(r'(?:(?:hiện|đang|currently|now)\s+)*(?:owns?|owned|sở hữu|nắm giữ|nắm)\s*(?:a |an )?(?:\d+(?:[.,]\d+)?\s*%\s*)?(?:stake in|of|cổ phần(?: (?:của|tại))?|vốn(?: (?:của|tại))?)?\s*',gap,re.I):
                ex.propose(page,a,'OWNS',b,raw,'text_ownership_span',loc,extra=context)
            if at=='Organization' and re.fullmatch(r'(?:is|was|là|hiện là)\s+(?:a |the |một )?(?:wholly[- ]owned )?(?:subsidiary of|công ty con của)\s*(?:the )?',gap,re.I):
                ex.propose(page,a,'SUBSIDIARY_OF',b,raw,'text_ownership_span',loc,extra=context)
        if at=='Organization' and bt in ('Person','Organization'):
            if re.fullmatch(r'(?:(?:is|was|được)\s+)?(?:(?:majority|wholly)[- ])?owned by\s*',gap,re.I):
                ex.propose(page,b,'OWNS',a,raw,'text_ownership_span',loc,extra=context)
        if at=='Organization' and bt=='Person':
            for relation,verb in [('APPOINTED',r'appointed|bổ nhiệm'),('DISMISSED',r'dismissed|miễn nhiệm')]:
                if not re.fullmatch(r'(?:(?:đã|chính thức|công bố|có nghị quyết|ra nghị quyết|ra quyết định|quyết định)\s+)*(?:'+verb+r')\s*(?:ông|bà)?\s*',gap,re.I):continue
                suffix=text[second[1]:]
                raw_clause=re.split(r'[.;]|\s+(?:in|on|vào năm|năm)\s+(?:19|20)\d{2}|\s+(?:thay thế|kế nhiệm|replacing|succeeding)\b',suffix,flags=re.I)[0]
                role_clause=raw_clause.strip()
                if not re.match(r'^(?:as(?: the| new)?|làm|giữ chức(?: vụ)?|from (?:his|her|the) (?:role|position) as)\s+',role_clause,re.I):continue
                simplified=re.sub(r'^(?:as(?: the| new)?|làm|giữ chức(?: vụ)?|from (?:his|her|the) (?:role|position) as)\s+','',role_clause,flags=re.I)
                role_orgs=[m for m in mentions if m[0]>=second[1] and m[1]<=second[1]+len(raw_clause) and ex.index.entities[m[2]]['type']=='Organization']
                for m in role_orgs:simplified=simplified.replace(text[m[0]:m[1]],'')
                extra=dict(attrs,role_text=role_clause)
                if len(role_orgs)==1:extra['role_company_id']=role_orgs[0][2]
                if roles(simplified) and clear_role_context(simplified):ex.propose(page,a,relation,b,raw,'text_event_span',loc,extra=extra)
