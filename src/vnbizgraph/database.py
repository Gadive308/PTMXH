import json
import os
from collections import Counter
from neo4j import GraphDatabase
from .schema import RELATIONS
from .storage import ROOT, digest, now, read_jsonl, save_json

def connect():
    uri=os.environ.get('NEO4J_URI','bolt://127.0.0.1:17687')
    password=os.environ.get('NEO4J_PASSWORD')
    return GraphDatabase.driver(uri,auth=(os.environ.get('NEO4J_USER','neo4j'),password) if password else None)

def import_snapshot(driver,nodes,edges,evidence):
    snapshot=digest(json.dumps([nodes,edges,evidence],sort_keys=True,ensure_ascii=False))
    ev={e['id']:e for e in evidence}
    with driver.session(database='neo4j') as session:
        session.run('CREATE CONSTRAINT vnbiz_entity_id IF NOT EXISTS FOR (n:VNBusinessEntity) REQUIRE n.id IS UNIQUE').consume()
        for typ in ('Person','Organization'):
            records=[dict(id=n['id'],name=n['name'],aliases=n['aliases'],in_vietnam_scope=n['in_vietnam_scope'],pages_json=json.dumps(n['pages'],ensure_ascii=False),
                          identity_method=n.get('identity_method','Wikipedia_page_and_language_links'),identity_status=n.get('identity_status','article_resolved'),
                          naming_evidence_json=json.dumps(n.get('mentions',[]),ensure_ascii=False),alias_evidence_json=json.dumps(n.get('alias_evidence',[]),ensure_ascii=False),identity_cautions_json=json.dumps(n.get('identity_cautions',[]),ensure_ascii=False),merged_ids=n.get('merged_ids',[])) for n in nodes if n['type']==typ]
            other='Organization' if typ=='Person' else 'Person'
            session.run(f'UNWIND $rows AS row MERGE (n:VNBusinessEntity {{id:row.id}}) SET n:{typ} REMOVE n:{other} SET n += row, n.snapshot=$snapshot',rows=records,snapshot=snapshot).consume()
        for typ in RELATIONS:
            records=[dict(id=e['id'],source=e['source'],target=e['target'],event_year=e['event_year'],evidence_ids=e['evidence_ids'],evidence_json=json.dumps([ev[i] for i in e['evidence_ids']],ensure_ascii=False),temporal_status=e['temporal_status'],review_status=e['review_status'],split=e['split']) for e in edges if e['type']==typ]
            session.run(f'UNWIND $rows AS row MATCH (a:VNBusinessEntity {{id:row.source}}), (b:VNBusinessEntity {{id:row.target}}) MERGE (a)-[r:{typ} {{id:row.id}}]->(b) SET r += row, r.dataset="vnbizgraph", r.snapshot=$snapshot',rows=records,snapshot=snapshot).consume()
        # Prune only previous snapshots owned by this importer, after successful upserts.
        session.run('MATCH (:VNBusinessEntity)-[r]->(:VNBusinessEntity) WHERE r.dataset="vnbizgraph" AND r.snapshot<>$s DELETE r',s=snapshot).consume()
        session.run('MATCH (n:VNBusinessEntity) WHERE n.snapshot<>$s AND NOT (n)--() DELETE n',s=snapshot).consume()
    return snapshot

def counts(driver):
    with driver.session(database='neo4j') as s:
        return {'nodes':s.run('MATCH (n:VNBusinessEntity) RETURN count(n) AS n').single()['n'],
                'edges':s.run('MATCH (:VNBusinessEntity)-[r]->(:VNBusinessEntity) WHERE r.dataset="vnbizgraph" RETURN count(r) AS n').single()['n'],
                'types':dict((r['type'],r['n']) for r in s.run('MATCH (:VNBusinessEntity)-[r]->(:VNBusinessEntity) WHERE r.dataset="vnbizgraph" RETURN type(r) AS type,count(r) AS n'))}

def main():
    data=ROOT/'data/processed'
    nodes,edges,evidence=[read_jsonl(data/f'{n}.jsonl') for n in ('nodes','edges','evidence')]
    with connect() as driver:
        driver.verify_connectivity()
        snapshot=import_snapshot(driver,nodes,edges,evidence)
        first=counts(driver)
        import_snapshot(driver,nodes,edges,evidence)
        second=counts(driver)
        expected={'nodes':len(nodes),'edges':len(edges),'types':dict(Counter(e['type'] for e in edges))}
        assert first==second==expected,(first,second,expected)
        with driver.session(database='neo4j') as s:
            stored_nodes={r['id'] for r in s.run('MATCH (n:VNBusinessEntity) RETURN n.id AS id')}
            stored_edges={r['id']:(r['source'],r['type'],r['target'],r['event_year'],tuple(sorted(r['evidence_ids']))) for r in s.run('MATCH (a:VNBusinessEntity)-[r]->(b:VNBusinessEntity) WHERE r.dataset="vnbizgraph" RETURN r.id AS id,a.id AS source,type(r) AS type,b.id AS target,r.event_year AS event_year,r.evidence_ids AS evidence_ids')}
            expected_edges={e['id']:(e['source'],e['type'],e['target'],e['event_year'],tuple(sorted(e['evidence_ids']))) for e in edges}
            assert stored_nodes=={n['id'] for n in nodes}, 'Node IDs differ on readback'
            assert stored_edges==expected_edges, 'Relationship endpoints, types, years or evidence IDs differ on readback'
            version=[r.data() for r in s.run('CALL dbms.components() YIELD name,versions,edition RETURN name,versions,edition')]
        result={'checked_at':now(),'snapshot':snapshot,'expected':expected,'first_import':first,'second_import':second,'idempotent':True,'exact_readback_verified':True,'server':version}
        save_json(ROOT/'results/neo4j_verification.json',result)
        print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
