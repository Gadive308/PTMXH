"""Typed infobox slots including source names with no dedicated article."""
import re
from .entities import plain, norm
from .mentions import resolve_mention, split_names, ORG_WORDS

def extract_structured_mentions(ex,page,subject,box):
    from .extract import roles,clear_role_context
    fields={norm(str(p.name)):str(p.value).strip() for p in box.params}
    typ=ex.index.entities[subject]['type']
    if typ!='Organization':return
    for field,value in fields.items():
        loc=f'infobox.{field}'
        if field in ('key people','keypeople','nhân vật chủ chốt','nhân vật chính','người chủ chốt','thành viên chủ chốt','chủ tịch','ceo','tổng giám đốc'):
            previous_role=None
            for segment in split_names(value):
                text=plain(segment)
                parts=re.split(r'\s*[(–—:]|\s+-\s+',text,maxsplit=1)
                name=parts[0];role_text=parts[1].strip(') ') if len(parts)>1 else field
                if roles(name) and clear_role_context(name):
                    previous_role=name
                    if len(parts)<2 or not parts[1].strip():continue
                    name,role_text=parts[1].strip(),name
                elif len(parts)==1 and previous_role:
                    role_text=previous_role;previous_role=None
                if not roles(role_text) or not clear_role_context(role_text):continue
                person=resolve_mention(ex.index,page,name,'Person',subject,loc,typed_slot=True)
                for rel in roles(role_text):
                    ex.propose(page,person,rel,subject,segment,'infobox_named_slot',loc,extra={'role_text':role_text})
        mapping={
            'founder':('FOUNDED',True),'founders':('FOUNDED',True),'người sáng lập':('FOUNDED',True),'người thành lập':('FOUNDED',True),'sáng lập':('FOUNDED',True),
            'parent':('SUBSIDIARY_OF',False),'parent company':('SUBSIDIARY_OF',False),'công ty mẹ':('SUBSIDIARY_OF',False),
            'subsidiaries':('SUBSIDIARY_OF',True),'subsid':('SUBSIDIARY_OF',True),'công ty con':('SUBSIDIARY_OF',True),
            'owner':('OWNS',True),'owners':('OWNS',True),'chủ sở hữu':('OWNS',True)}
        if field not in mapping:continue
        rel,reverse=mapping[field]
        values=split_names(value)
        if rel=='FOUNDED':values=[part for item in values for part in re.split(r'\s+(?:and|và)\s+|,',item)]
        for item in values:
            cleaned=re.sub(r'\s*\(\s*\d+(?:[.,]\d+)?\s*%\s*\)\s*$','',item)
            name=plain(cleaned)
            expected='Organization' if rel=='SUBSIDIARY_OF' or re.search(ORG_WORDS,name,re.I) else 'Person'
            if rel=='OWNS' and expected=='Person' and not re.search(r'\s',name):continue
            eid=resolve_mention(ex.index,page,cleaned,expected,subject,loc,typed_slot=True,scope=rel=='SUBSIDIARY_OF' and reverse and ex.index.entities[subject]['in_vietnam_scope'])
            if not eid:continue
            a,b=(eid,subject) if reverse else (subject,eid)
            reason=None
            if rel=='SUBSIDIARY_OF' and not reverse:
                pct=[float(x.replace(',','.')) for x in re.findall(r'(\d+(?:[.,]\d+)?)\s*%',plain(value))]
                if len(values)>1 or any(x<=50 for x in pct):reason='parent_field_lists_shareholders_without_control'
            if rel=='OWNS' and re.search(r'\bvia\b|thông qua',plain(value),re.I):reason='indirect_ownership_needs_review'
            extra={};evidence=item
            if rel=='FOUNDED':
                date_field=next((k for k in ('foundation','founded','thành lập','ngày thành lập') if fields.get(k)),None)
                if date_field:
                    extra['foundation_date_text']=plain(fields[date_field]);evidence+=f'\n{date_field} = {fields[date_field]}'
            ex.propose(page,a,rel,b,evidence,'infobox_named_slot',loc,extra=extra,reject=reason)
