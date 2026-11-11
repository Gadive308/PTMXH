"""Header-aware Wikipedia tables with rowspan/colspan handling and evidence."""
import re
from dataclasses import dataclass
import mwparserfromhell as mw
from .entities import norm, plain, strip_refs
from .mentions import resolve_mention, split_names, name_key

@dataclass
class Cell:
    raw:str
    header:bool=False
    colspan:int=1
    rowspan:int=1

def table_rows(table):
    """Expand span geometry. Reject nested/overlapping malformed structures."""
    # mwparser treats an empty caption marker as a td containing '+'.
    code=mw.parse(re.sub(r'^\|\+\s*$', '',table,flags=re.M))
    roots=[t for t in code.filter_tags(recursive=False) if str(t.tag)=='table']
    if len(roots)!=1:return []
    root=roots[0]
    if any(str(t.tag)=='table' for t in root.contents.filter_tags()):return []
    chunks=[]; initial=[]
    for tag in root.contents.filter_tags(recursive=False):
        kind=str(tag.tag)
        if kind=='tr':
            if initial:chunks.append(initial);initial=[]
            chunks.append([t for t in tag.contents.filter_tags(recursive=False) if str(t.tag) in ('td','th')])
        elif kind in ('td','th'):initial.append(tag)
    if initial:chunks.append(initial)
    pending={}; rows=[]
    for tags in chunks:
        cells={}; future={}
        for col,(remaining,cell) in pending.items():
            cells[col]=cell
            if remaining>1:future[col]=(remaining-1,cell)
        col=0
        for tag in tags:
            attrs={norm(str(a.name)):str(a.value or '').strip(' "\'') for a in tag.attributes}
            try:cs=int(attrs.get('colspan','1'));rs=int(attrs.get('rowspan','1'))
            except ValueError:return []
            if not (1<=cs<=30 and 1<=rs<=500):return []
            while col in cells:col+=1
            cell=Cell(str(tag.contents),str(tag.tag)=='th',cs,rs)
            for offset in range(cs):
                if col+offset in cells:return []
                cells[col+offset]=cell
                if rs>1:future[col+offset]=(rs-1,cell)
            col+=cs
        pending=future
        if cells:rows.append([cells.get(i,Cell('')) for i in range(max(cells)+1)])
    return rows

def extract_table(ex,page,subject,table,ti,section):
    from .extract import roles, ROLE_REJECT, clear_role_context
    rows=table_rows(table)
    headers=None;group=''; subject_type=ex.index.entities[subject]['type']
    caption_match=re.search(r'^\|\+\s*([^\n]+)',table,re.M)
    caption=plain(caption_match[1]) if caption_match else ''
    office=re.fullmatch(r'(Chief executives?|Chief executive officers?|CEOs?|Chairpersons?|Chairmen) of (.+)',caption,re.I)
    caption_role=None
    if office and subject_type=='Organization' and ex.index.resolve(page['language'],office[2])==subject:
        caption_role='CHAIRPERSON_OF' if office[1].lower().startswith('chair') else 'CEO_OF'
    for ri,row in enumerate(rows):
        if all(c.header for c in row):
            headers=[plain(c.raw) for c in row];continue
        if len({id(c) for c in row})==1 and row[0].colspan>1:
            group=plain(row[0].raw);continue
        if not headers or len(row)!=len(headers):continue
        loc=f'table.{ti}.row.{ri}'
        hdr=[norm(h) for h in headers]
        context=' / '.join(x for x in (section,group) if x)
        def evidence_for(columns,override=None):
            # Only relation-bearing cells enter negation/time parsing. A future
            # headcount forecast in an unrelated column must not negate a role.
            override=override or {}
            return 'Section: '+section+'\nGroup: '+group+'\n'+ '\n'.join(f'{headers[i]} = {override.get(i,row[i].raw)}' for i in sorted(set(columns)))
        if caption_role and hdr.count('name')==hdr.count('term')==1:
            nc,tc=hdr.index('name'),hdr.index('term')
            term=plain(row[tc].raw)
            years=re.fullmatch(r'((?:19|20)\d{2})\s*[-–—]\s*((?:19|20)\d{2}|present)',term,re.I)
            if years and (years[2].lower()=='present' or int(years[2])>=int(years[1])):
                name=re.sub(r'\s*\(interim\)\s*$','',row[nc].raw,flags=re.I)
                person=resolve_mention(ex.index,page,name,'Person',subject,loc,typed_slot=True)
                extra={'role_text':office[1],'term_text':term,'temporal_status':'current_as_reported' if years[2].lower()=='present' else 'historical'}
                ex.propose(page,person,caption_role,subject,'Caption: '+caption+'\n'+evidence_for([nc,tc]),'table_header',loc,extra=extra)
        # A role cell can name its own company even when the article is a
        # ranking of people. Adjacent wealth/investment cells aren't employers.
        if subject_type=='SourceContext':
            nc=[i for i,h in enumerate(hdr) if h in ('họ và tên','họ tên','name')]
            pc=[i for i,h in enumerate(hdr) if h in ('chức danh','chức vụ','position','role')]
            if len(nc)==len(pc)==1:
                person=resolve_mention(ex.index,page,row[nc[0]].raw,'Person',subject,loc,typed_slot=True)
                for item in split_names(row[pc[0]].raw) if person else []:
                    role=plain(item)
                    company=re.search(r'\b(?:tổng công ty|công ty|CTCP|ngân hàng|tập đoàn)\s+\S',role,re.I)
                    if not company:continue
                    prefix=role[:company.start()].strip().replace('HĐQT','hội đồng quản trị')
                    if not clear_role_context(prefix):continue
                    target=resolve_mention(ex.index,page,role[company.start():],'Organization',subject,loc,typed_slot=True)
                    extra={'role_text':role[:company.start()].strip(),'section_context':section}
                    year=re.fullmatch(r'(?:Năm |Year )?((?:19|20)\d{2})',section.split(' / ')[-1],re.I)
                    if year:extra['as_reported_in_year']=year[1]
                    for rel in roles(prefix):
                        ex.propose(page,person,rel,target,evidence_for([nc[0],pc[0]],{pc[0]:item}),'table_header',loc,extra=extra)
        org_cols=[i for i,h in enumerate(hdr) if re.fullmatch(r'(?:tên )?(?:doanh nghiệp|công ty|tập đoàn|pháp nhân|ngân hàng)|company(?: name)?|bank(?: name)?|subsidiar(?:y|ies)|name of (?:company|bank)|tên đơn vị|đơn vị thành viên',h)]
        # Prefer the legal name when the table has both abbreviated and full names.
        type_cols=[i for i,h in enumerate(hdr) if h in ('type','phân loại','loại hình')]
        equity_cols=[i for i,h in enumerate(hdr) if re.fullmatch(r"tỷ lệ sở hữu|tỉ lệ sở hữu|tỷ lệ vốn góp|ownership|shareholding|stake|ownership percentage|group's equity\s*shareholding",h)]
        if not org_cols and len(equity_cols)==1 and re.search(r'member companies|subsidiaries|công ty thành viên|công ty con',context,re.I):
            org_cols=[i for i,h in enumerate(hdr) if h in ('name','tên')]
        if len(org_cols)>1:
            legal=[i for i in org_cols if 'pháp nhân' in hdr[i]]
            org_cols=legal or org_cols[:1]
        org=None
        if len(org_cols)==1:
            oc=org_cols[0]
            group_context=group or section
            group_member=bool(re.search(r'công ty con|subsidiar',group_context,re.I)) and not re.search(r'liên kết|liên doanh|associat|joint.venture|dưới 50|under 50',group_context,re.I)
            if len(type_cols)==1:
                group_member=norm(plain(row[type_cols[0]].raw)) in ('subsidiary','công ty con')
            # Explicit corporate-group membership establishes relevance to the
            # Vietnamese group, but does not by itself establish control.
            scope_member=group_member or bool(re.search(r'tập đoàn thành viên|công ty thành viên',group_context,re.I))
            listed_domestic=subject_type=='SourceContext' and not re.search(r'foreign|nước ngoài|overseas',context,re.I)
            org=resolve_mention(ex.index,page,row[oc].raw,'Organization',subject,loc+f'.col.{oc}',typed_slot=True,scope=(scope_member or listed_domestic) and ex.index.entities[subject]['in_vietnam_scope'])
            if org:
                # Same-row name/legal-name columns are explicit alias evidence.
                for ai,h in enumerate(hdr):
                    if ai!=oc and re.fullmatch(r'tên tập đoàn|tên công ty|tên viết tắt',h):
                        alias=plain(row[ai].raw)
                        if alias and len(alias)<100:
                            if not hasattr(ex.index,'mention_lookup'):ex.index.mention_lookup={}
                            previous=ex.index.mention_lookup.get(('Organization','exact_corporate_name',name_key(alias))) or ex.index.resolve(page['language'],alias)
                            if previous and previous!=org:
                                if not hasattr(ex.index,'explicit_identity_pairs'):ex.index.explicit_identity_pairs=[]
                                ex.index.explicit_identity_pairs.append({'a':previous,'b':org,'revision_url':page['revision_url'],'locator':loc})
                            ex.index.mention_lookup[('Organization','exact_corporate_name',name_key(alias))]=org
                if group_member and subject_type=='Organization' and not re.search(r'gián tiếp|indirect',context,re.I):
                    ex.propose(page,org,'SUBSIDIARY_OF',subject,evidence_for([oc]+type_cols),'table_header',loc,extra={'table_context':context,'ownership_percent':None})
        # Role columns relate to the row's organization, otherwise the article.
        target=org or (subject if subject_type=='Organization' else None)
        if target:
            for ci,(head,cell) in enumerate(zip(headers,row)):
                rels=roles(head)
                if not rels:continue
                # Role header must not name another organization or other clause.
                if not clear_role_context(head):continue
                for name in split_names(cell.raw):
                    person=resolve_mention(ex.index,page,name,'Person',subject,loc+f'.col.{ci}',typed_slot=True)
                    for rel in rels:
                        ex.propose(page,person,rel,target,evidence_for(([oc] if org else [])+[ci],{ci:name}),'table_header',loc,extra={'role_text':head,'table_context':context,'ownership_percent':None})
            # Tables with one Name column and a distinct Position column.
            name_cols=[i for i,h in enumerate(hdr) if re.fullmatch(r'họ (?:và )?tên|tên|name|lãnh đạo',h)]
            position_cols=[i for i,h in enumerate(hdr) if re.fullmatch(r'chức vụ|chức danh|position|role|title',h)]
            if len(name_cols)==len(position_cols)==1:
                pc,nc=position_cols[0],name_cols[0];role_text=plain(row[pc].raw)
                if clear_role_context(role_text):
                    person=resolve_mention(ex.index,page,row[nc].raw,'Person',subject,loc+f'.col.{nc}',typed_slot=True)
                    for rel in roles(role_text):ex.propose(page,person,rel,target,evidence_for(([oc] if org else [])+[nc,pc]),'table_header',loc,extra={'role_text':role_text,'ownership_percent':None})
        # Subsidiary list cell belongs to its ROW parent, not the article parent.
        if org:
            for ci,head in enumerate(headers):
                if ci!=oc and re.fullmatch(r'(?:(?:tên|các) )?công ty con|subsidiaries',norm(head)):
                    for name in split_names(row[ci].raw):
                        child=resolve_mention(ex.index,page,name,'Organization',subject,loc+f'.col.{ci}',typed_slot=True,scope=ex.index.entities[org]['in_vietnam_scope'])
                        ex.propose(page,child,'SUBSIDIARY_OF',org,evidence_for([oc,ci],{ci:name}),'table_header',loc,extra={'table_context':context,'ownership_percent':None})
            # Direct shareholding needs a dedicated percentage column.
            if len(equity_cols)==1 and subject_type=='Organization' and not re.search(r'gián tiếp|indirect|cổ đông|shareholders?',context,re.I):
                pct=plain(row[equity_cols[0]].raw)
                if re.fullmatch(r'\d+(?:[.,]\d+)?\s*%',pct) and 0<float(pct[:-1].replace(',','.'))<=100:
                    ex.propose(page,subject,'OWNS',org,evidence_for([oc,equity_cols[0]]),'table_header',loc,extra={'ownership_percent':pct.replace(',','.'),'table_context':context})

def extract_lists(ex,page,subject,raw):
    """Lists in explicit leadership/subsidiary sections, with heading context."""
    from .extract import roles,clear_role_context,ROLE_REJECT
    if ex.index.entities[subject]['type']!='Organization':return
    extract_codeshares(ex,page,subject)
    hierarchy={}
    role_lists={}
    for li,line in enumerate(raw.splitlines()):
        heading=re.match(r'^(={2,6})\s*(.*?)\s*\1\s*$',line)
        if heading:
            role_lists.clear()
            level=len(heading[1]);hierarchy={k:v for k,v in hierarchy.items() if k<level};hierarchy[level]=plain(heading[2]);continue
        if not re.match(r'^\s*[*#]',line):continue
        section=' / '.join(hierarchy.values());value=re.sub(r'^\s*[*#]+\s*','',line)
        text=plain(value);loc=f'list.line.{li}'
        marker=re.match(r'^\s*([*#]+)',line)[1]
        role_lists={k:v for k,v in role_lists.items() if marker.startswith(k) and len(k)<len(marker)}
        leaf=next(reversed(hierarchy.values()),'')
        if len(marker)==1 and re.fullmatch(r'(?:các )?công ty thành viên|member companies',leaf,re.I):
            if re.match(r'^(?:tổng công ty|công ty|ngân hàng|tập đoàn|CTCP)\b',text,re.I):
                org=resolve_mention(ex.index,page,value,'Organization',subject,loc,typed_slot=True)
                ex.propose(page,org,'MEMBER_COMPANY_OF',subject,'Section: '+section+'\n'+line,'section_list',loc,extra={'section_context':section})
        if text.endswith(':'):
            label=re.sub(r'^(?:các|những)\s+','',text[:-1].strip(),flags=re.I)
            if re.fullmatch(r'thành viên|members',label,re.I) and re.search(r'hội đồng quản trị|board of directors',leaf,re.I):label=leaf+' '+label if page['language']=='en' else 'thành viên hội đồng quản trị'
            if roles(label) and clear_role_context(label):role_lists[marker]=(label,line)
        elif role_lists:
            label,parent=role_lists[max(role_lists,key=len)]
            person=resolve_mention(ex.index,page,value,'Person',subject,loc,typed_slot=True)
            for rel in roles(label):ex.propose(page,person,rel,subject,'Section: '+section+'\n'+parent+'\n'+line,'section_list',loc,extra={'role_text':label,'section_context':section})
        subsidiary_heading=re.fullmatch(r'(?:các |danh sách (?:các )?)?công ty con(?: trực thuộc)?|(?:major |principal |direct |wholly.owned )?subsidiaries',leaf,re.I)
        if len(marker)==1 and subsidiary_heading and not re.search(r'liên kết|liên doanh|joint.venture|associat|gián tiếp|indirect|non.profit|dưới 50|under 50|founder of',section,re.I):
            # Only a name, optional explanatory tail after a colon/dash/comma.
            name=re.split(r'\s*[:;]|\s+[–—]\s+',value,maxsplit=1)[0]
            if not re.search(r'\b(?:joint venture|associate company|minority stake|liên doanh|công ty liên kết)\b',text,re.I):
                legal=re.match(r'(.+?\b(?:Co\.,?\s*Ltd|Ltd|Limited|Corporation|Inc|Sp\.\s*z\s+o\.\s*o))\b\.?\s*(?:,\s+|\s+in\s+|\.\s+[A-Z])',plain(name),re.I)
                if legal:name=legal[1]
                org=resolve_mention(ex.index,page,name,'Organization',subject,loc,typed_slot=True,scope=ex.index.entities[subject]['in_vietnam_scope'])
                ex.propose(page,org,'SUBSIDIARY_OF',subject,'Section: '+section+'\n'+line,'section_list',loc)
        if not re.search(r'lãnh đạo|quản trị|giám đốc|chair|board|management|leadership|executive|president|\b(?:CEO|CFO|COO)\b',section,re.I):continue
        if ':' in text:
            first,last=value.split(':',1)
            if roles(plain(first)) and clear_role_context(plain(first)):
                role_text=plain(first);name=last
            elif roles(plain(last)) and clear_role_context(plain(last)):
                name=first;role_text=plain(last)
            elif re.fullmatch(r'\s*(?:19|20)\d{2}\s*[-–—]\s*(?:(?:19|20)\d{2}|nay|present)\s*',plain(first),re.I) and roles(next(reversed(hierarchy.values()),'')):
                name=last;role_text=next(reversed(hierarchy.values()))
            else:continue
        else:
            role_text=next(reversed(hierarchy.values()),'')
            role_header=re.sub(r'^(?:các|danh sách|previous|former|past|current)\s+','',role_text,flags=re.I)
            if not roles(role_header) or not clear_role_context(role_header):continue
            name=value
        person=resolve_mention(ex.index,page,name,'Person',subject,loc,typed_slot=True)
        for rel in roles(role_text):
            historical=bool(re.search(r'(?:19|20)\d{2}\s*[-–—]\s*(?:19|20)\d{2}',text) or re.search(r'previous|former|past|nguyên|cựu|qua các thời kỳ',role_text,re.I))
            extra={'role_text':role_text,'section_context':section}
            if historical:extra['temporal_status']='historical'
            ex.propose(page,person,rel,subject,'Section: '+section+'\n'+line,'section_list',loc,extra=extra)

def extract_codeshares(ex,page,subject):
    """A carrier's explicit agreement list, anchored to its own named declaration."""
    if 'codeshare' not in page['wikitext'].lower():return
    active=False
    declaration=''
    for number,line in enumerate(strip_refs(page['wikitext']).splitlines()):
        heading=re.fullmatch(r'(={2,6})\s*(.+?)\s*\1',line.strip())
        if heading:
            active=norm(plain(heading[2]))=='codeshare agreements'
            declaration=''
            continue
        if not active:continue
        if not declaration:
            label=plain(line)
            match=re.fullmatch(r'(.+?) (?:codeshares|has (?:a )?codeshare agreements?) with the following airlines\s*:',label,re.I)
            if match and ex.index.resolve(page['language'],match[1])==subject:declaration=line
            continue
        link=re.fullmatch(r'\s*\*\s*\[\[([^|\]:]+)(?:\|[^\]]+)?\]\]\s*',line)
        if not link:
            if re.match(r'^\s*(?:[A-Z]|\*\*)',line):declaration=''
            continue
        target=ex.index.resolve_link(page['language'],link[1])
        if not target or ex.index.entities[target]['type']!='Organization':continue
        a,b=sorted((subject,target))
        ex.propose(page,a,'CODESHARES_WITH',b,'Section: Codeshare agreements\n'+declaration+'\n'+line,'section_list',f'codeshare.line.{number}',extra={'section_context':'Codeshare agreements'})
