"""Conservative graph-supported identity resolution for source-only names."""
import re
import unicodedata
from collections import defaultdict
from .mentions import name_key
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
    for eid in used:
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
    for eid in used:
        if entities[eid]['type']=='Person':people[name_key(entities[eid]['name'])].add(eid)
    for key,ids in people.items():
        ordered=sorted(ids)
        for i,a in enumerate(ordered):
            for b in ordered[i+1:]:
                if employers[a]&employers[b]:merge(a,b,'exact_person_name_and_shared_corporate_endpoint')
    # English Wikipedia sometimes writes Vietnamese names without accents.
    # Permit only ASCII -> one accented candidate, with the same employer;
    # never merge two differently accented Vietnamese names by accent removal.
    transliterations=defaultdict(set)
    for eid in used:
        if entities[eid]['type']!='Person':continue
        folded=''.join(c for c in unicodedata.normalize('NFD',name_key(entities[eid]['name']).replace('đ','d')) if not unicodedata.combining(c))
        transliterations[folded].add(eid)
    for ids in transliterations.values():
        for a in ids:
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
    for eid in used:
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
        if candidate['source'] in quarantine or candidate['target'] in quarantine:
            candidate['status']='review';candidate['reason']='identity_same_name_without_corroboration'
        event=candidate['attributes'].get('event_year') if RELATIONS[candidate['type']]['kind']=='event' else ''
        candidate['id']='edge:'+digest('|'.join((candidate['source'],candidate['type'],candidate['target'],event or '')))[:24]
    ex.edges=new_edges
    return {'merges':log,'unresolved_name_groups':conflicts,'quarantined_edges':dropped,'policy':'Exact company names normalize legal forms; people need exact name plus common corporate endpoint. Remaining unlinked person homonyms are excluded from accepted graph.'}
