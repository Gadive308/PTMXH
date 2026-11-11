import csv
import json
from collections import Counter
from urllib.parse import urlparse
from .collect import load_pages,load_snapshot
from .entities import plain,norm,infoboxes
from .schema import RELATIONS
from .storage import ROOT, digest, now, read_json, read_jsonl, save_json

def main():
    nodes=read_jsonl(ROOT/'data/processed/nodes.jsonl')
    edges=read_jsonl(ROOT/'data/processed/edges.jsonl')
    evidence=read_jsonl(ROOT/'data/processed/evidence.jsonl')
    entities={n['id']:n for n in nodes}; evs={e['id']:e for e in evidence}
    snapshot=read_json(ROOT/'data/processed/input_snapshot.json')
    if snapshot:
        pages=load_snapshot(ROOT/'data/processed/input_snapshot.json')+load_snapshot(ROOT/'data/processed/input_snapshot.json','historical')
    else:pages=load_pages()
    raw={(p['language'],p['page_id'],p['revision_id']):p for p in pages}
    errors=[]
    visible_source={}
    naming_gaps=[]
    if len(entities)!=len(nodes): errors.append('duplicate node IDs')
    if len({e['id'] for e in edges})!=len(edges): errors.append('duplicate edge IDs')
    for entity in nodes:
        if entity['type'] not in ('Person','Organization'):errors.append('non-core node type')
        if not entity['pages']:
            if not entity.get('mentions'):errors.append('source-only entity has no naming evidence')
            for mention in entity.get('mentions',[]):
                page=raw.get((mention['language'],mention['page_id'],mention['revision_id']))
                if not page or mention['revision_id']!=page['revision_id']:errors.append('entity mention revision mismatch')
                if not mention['name_in_source'].strip() or not mention['type_basis']:errors.append('empty typed name evidence')
                key=(mention['language'],mention['page_id'],mention['revision_id'])
                if page and key not in visible_source:
                    # strip_code omits template bodies; Infobox values are also
                    # visible source text and must be checked explicitly.
                    values=' '.join(plain(str(field.value)) for box in infoboxes(page) for field in box.params)
                    visible_source[key]=norm(plain(page['wikitext'])+' '+values)
                if page and norm(mention['name_in_source']) not in visible_source[key]:
                    errors.append('entity name absent from visible source')
                    naming_gaps.append({'entity_id':entity['id'],'entity_name':entity['name'],'mention':mention})
    triples=set()
    for edge in edges:
        key=(edge['source'],edge['type'],edge['target'],edge['event_year'])
        if key in triples: errors.append('duplicate semantic edge')
        triples.add(key)
        if edge['source']==edge['target']: errors.append('self relationship')
        if not any(entities[edge[k]]['in_vietnam_scope'] for k in ('source','target')):errors.append('no Vietnam-scoped endpoint')
        rel=RELATIONS[edge['type']]
        for endpoint in ('source','target'):
            if edge[endpoint] not in entities or entities[edge[endpoint]]['type'] not in rel[endpoint]: errors.append('invalid endpoint type')
        if not edge['evidence_ids']: errors.append('missing evidence')
        for eid in edge['evidence_ids']:
            ev=evs[eid]
            if any(urlparse(ev[k]).hostname not in ('vi.wikipedia.org','en.wikipedia.org') for k in ('url','revision_url')): errors.append('forbidden data source')
            page=raw[(ev['language'],ev['page_id'],ev['revision_id'])]
            if ev['revision_id']!=page['revision_id']: errors.append('revision mismatch')
            if not ev['text'].strip(): errors.append('empty evidence text')
    for page in pages:
        if page['sha256']!=digest(page['wikitext']): errors.append('raw SHA256 mismatch')
    used={e[k] for e in edges for k in ('source','target')}
    if set(entities)!=used: errors.append('unconnected counted nodes')
    if errors:
        save_json(ROOT/'results/naming_evidence_gaps.json',naming_gaps)
        save_json(ROOT/'results/data_audit.json',{'checked_at':now(),'passed':False,'nodes':len(nodes),'edges':len(edges),'errors':dict(Counter(errors))})
        raise AssertionError(Counter(errors))
    result={'checked_at':now(),'passed':True,'nodes':len(nodes),'edges':len(edges),'raw_pages':len({(p['language'],p['page_id']) for p in pages}),'raw_hashes_verified':len(pages),
            'checks':['unique canonical IDs','unique semantic edges','typed endpoints and direction schema','no self edges','every counted node incident to accepted edge','source-only names have typed naming evidence and matching revision','every edge has a Vietnam-scoped endpoint','every accepted edge has nonempty evidence','only vi/en Wikipedia evidence URLs','revision IDs match cached pages','SHA256 raw page integrity'],
            'not_proven':['semantic truth','independent Precision','all homonyms and cross-language duplicates resolved']}
    save_json(ROOT/'results/data_audit.json',result)
    save_json(ROOT/'results/naming_evidence_gaps.json',[])
    # CSVs are flat convenient exports. JSONL retains complete nested evidence.
    folder=ROOT/'data/processed'
    for name,rows in [('nodes',nodes),('edges',edges),('evidence',evidence)]:
        with (folder/f'{name}.csv').open('w',encoding='utf-8-sig',newline='') as f:
            fields=list(dict.fromkeys(k for row in rows for k in row)) if rows else ['id']; writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
            writer.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in row.items()} for row in rows)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
