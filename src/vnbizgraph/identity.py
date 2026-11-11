"""Conservative graph-supported identity resolution for source-only names."""
import re
import unicodedata
from collections import defaultdict
from .mentions import name_key,valid_name
from .storage import digest
from .schema import RELATIONS

def corporate_key(name):
    value=name_key(name)
    value=re.sub(r'^(?:công ty|tập đoàn|ngân hàng)\s+','',value)
    # Legal FORMS remain significant: a CP and TNHH with similar names are
    # different entities unless the source explicitly establishes an alias.
    return value

def reconcile(ex):
    used={e[k] for e in ex.edges.values() for k in ('source','target')}
    entities=ex.index.entities
    parent={eid:eid for eid in used}
    def find(eid):
        while parent[eid]!=eid:parent[eid]=parent[parent[eid]];eid=parent[eid]
        return eid
    log=[]
    def merge(a,b,reason):
        a,b=find(a),find(b)
        if a==b:return
        # Dedicated article IDs win; never merge separate article identities here.
        if entities[a]['pages'] and entities[b]['pages']:return
        if entities[b]['pages'] or (not entities[a]['pages'] and b<a):a,b=b,a
        parent[b]=a;log.append({'source':b,'canonical':a,'reason':reason})
    for pair in getattr(ex.index,'explicit_identity_pairs',[]):
        if pair['a'] in used and pair['b'] in used:merge(pair['a'],pair['b'],'same_row_name_and_legal_name: '+pair['revision_url']+' '+pair['locator'])
    groups=defaultdict(set)
    for eid in sorted(used):
        entity=entities[eid]
        if entity['type']=='Organization':
            for alias in entity['aliases']:
                key=corporate_key(alias)
                if len(key)>=4:groups[key].add(eid)
    for key,ids in groups.items():
        roots={find(eid) for eid in ids}
        if len(roots)<2 or sum(bool(entities[eid]['pages']) for eid in roots)>1:continue
        ordered=sorted(roots)
        for eid in ordered[1:]:merge(ordered[0],eid,'exact_name_with_legal_spelling_normalization')
    employers=defaultdict(set)
    for edge in ex.edges.values():
        src,dst=edge['source'],edge['target']
        if entities[src]['type']=='Person' and entities[dst]['type']=='Organization':employers[src].add(find(dst))
        if entities[dst]['type']=='Person' and entities[src]['type']=='Organization':employers[dst].add(find(src))
    people=defaultdict(set)
    for eid in sorted(used):
        if entities[eid]['type']=='Person':
            people[name_key(entities[eid]['name'])].add(eid)
            for alias in entities[eid]['aliases']:
                if valid_name(alias,'Person',typed_slot=True):people[name_key(alias)].add(eid)
    for key,ids in people.items():
        ordered=sorted(ids)
        for i,a in enumerate(ordered):
            for b in ordered[i+1:]:
                if employers[a]&employers[b]:merge(a,b,'explicit_person_name_or_alias_and_shared_corporate_endpoint')
    # English Wikipedia sometimes writes Vietnamese names without accents.
    # Permit only ASCII -> one accented candidate, with the same employer;
    # never merge two differently accented Vietnamese names by accent removal.
    transliterations=defaultdict(set)
    for eid in sorted(used):
        if entities[eid]['type']!='Person':continue
        folded=''.join(c for c in unicodedata.normalize('NFD',name_key(entities[eid]['name']).replace('đ','d')) if not unicodedata.combining(c))
        transliterations[folded].add(eid)
    for ids in transliterations.values():
        for a in sorted(ids):
            if not entities[a]['name'].isascii():continue
            matches={find(b) for b in ids if not entities[b]['name'].isascii() and employers[a]&employers[b]}
            if len(matches)==1:merge(a,next(iter(matches)),'unaccented_name_and_shared_corporate_endpoint')
    conflicts=[];quarantine=set()
    for key,ids in people.items():
        roots={find(eid) for eid in ids}
        if len(roots)>1 and any(not entities[eid]['pages'] for eid in roots):
            unresolved={eid for eid in roots if not entities[eid]['pages']}
            quarantine.update(unresolved)
            conflicts.append({'normalized_name':key,'entity_ids':sorted(roots),'status':'review_same_name_without_corroboration'})
    for eid in sorted(used):
        root=find(eid)
        if root==eid:continue
        target,other=entities[root],entities[eid]
        target['aliases']=sorted(set(target['aliases'])|set(other['aliases']))
        target.setdefault('mentions',[]).extend(m for m in other.get('mentions',[]) if m not in target.get('mentions',[]))
        target.setdefault('merged_ids',[]).append(eid)
        if target['type']=='Person' and target['name'].isascii() and not other['name'].isascii():target['name']=other['name']
        target['in_vietnam_scope']=target['in_vietnam_scope'] or other['in_vietnam_scope']
    new_edges={};dropped=0
    for edge in ex.edges.values():
        edge['source'],edge['target']=find(edge['source']),find(edge['target'])
        if edge['type']=='CODESHARES_WITH':edge['source'],edge['target']=sorted((edge['source'],edge['target']))
        if edge['source'] in quarantine or edge['target'] in quarantine or edge['source']==edge['target']:
            dropped+=1;continue
        edge['id']='edge:'+digest('|'.join((edge['source'],edge['type'],edge['target'],edge['event_year'] or '')))[:24]
        if edge['id'] not in new_edges:new_edges[edge['id']]=edge
        else:
            old=new_edges[edge['id']]
            old['evidence_ids']=sorted(set(old['evidence_ids'])|set(edge['evidence_ids']))
            if edge['split']=='development':old['split']='development'
    for candidate in ex.candidates:
        for end in ('source','target'):
            if candidate[end] in parent:candidate[end]=find(candidate[end])
        if candidate['type']=='CODESHARES_WITH':candidate['source'],candidate['target']=sorted((candidate['source'],candidate['target']))
        if candidate['source'] in quarantine or candidate['target'] in quarantine:
            candidate['status']='review';candidate['reason']='identity_same_name_without_corroboration'
        event=candidate['attributes'].get('event_year') if RELATIONS[candidate['type']]['kind']=='event' else ''
        candidate['id']='edge:'+digest('|'.join((candidate['source'],candidate['type'],candidate['target'],event or '')))[:24]
    ex.edges=new_edges
    subsidiaries={(e['source'],e['target']) for e in new_edges.values() if e['type']=='SUBSIDIARY_OF'}
    redundant={k for k,e in new_edges.items() if e['type']=='MEMBER_COMPANY_OF' and (e['source'],e['target']) in subsidiaries}
    for key in redundant:del new_edges[key]
    for candidate in ex.candidates:
        if candidate['id'] in redundant and candidate['status']=='accepted_rule':
            candidate.update(status='review',reason='group_membership_already_represented_by_subsidiary')
    # One explicit appointment predicate is counted as an event. Do not also
    # count its paraphrase as a role state; independent role evidence survives.
    from .extract import roles
    appointment_observations=set()
    for edge in new_edges.values():
        if edge['type']!='APPOINTED':continue
        for evid in edge['evidence_ids']:
            ev=ex.evidence[evid];company=ev['attributes'].get('role_company_id',edge['source'])
            if company in parent:company=find(company)
            for role in roles(ev['attributes'].get('role_text','')):
                appointment_observations.add((edge['target'],role,company,ev['language'],ev['revision_id'],ev['text']))
    suppressed=set()
    for key,edge in list(new_edges.items()):
        keep=[]
        for evid in edge['evidence_ids']:
            ev=ex.evidence[evid]
            observation=(edge['source'],edge['type'],edge['target'],ev['language'],ev['revision_id'],ev['text'])
            if observation in appointment_observations:suppressed.add(evid)
            else:keep.append(evid)
        if keep:edge['evidence_ids']=keep
        else:del new_edges[key]
    for candidate in ex.candidates:
        if candidate['evidence_id'] in suppressed and candidate['status']=='accepted_rule':
            candidate.update(status='review',reason='role_state_duplicate_of_explicit_appointment_event')
    return {'merges':log,'unresolved_name_groups':conflicts,'quarantined_edges':dropped,'appointment_state_observations_suppressed':len(suppressed),'policy':'Exact company names normalize legal forms; people need exact name plus common corporate endpoint. Remaining unlinked person homonyms are excluded from accepted graph.'}
