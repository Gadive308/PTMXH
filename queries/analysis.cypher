// Counts exclude metadata and derived projections.
MATCH (n:VNBusinessEntity) RETURN labels(n) AS labels, count(n) AS nodes;
MATCH (:VNBusinessEntity)-[r]->(:VNBusinessEntity)
WHERE r.dataset = 'vnbizgraph'
RETURN type(r) AS relation, count(r) AS edges ORDER BY edges DESC;

// All-time degree, counting each accepted typed edge; direction ignored here.
MATCH (n:VNBusinessEntity)-[r]-(:VNBusinessEntity)
WHERE r.dataset = 'vnbizgraph'
RETURN n.name AS entity, count(r) AS degree ORDER BY degree DESC LIMIT 20;

// Evidence inspection, including exact Wikipedia revision.
MATCH (a:VNBusinessEntity)-[r]->(b:VNBusinessEntity)
WHERE r.dataset = 'vnbizgraph'
RETURN a.name, type(r), b.name, r.evidence_json LIMIT 30;

// Set $source and $target to IDs from nodes.jsonl; historical undirected path.
MATCH (a:VNBusinessEntity {id:$source}), (b:VNBusinessEntity {id:$target})
MATCH p=shortestPath((a)-[*..30]-(b))
WHERE all(r IN relationships(p) WHERE r.dataset='vnbizgraph')
AND all(n IN nodes(p) WHERE n:VNBusinessEntity)
RETURN p;

// GDS is OPTIONAL and is not installed by bootstrap_neo4j.py.
// NetworkX analysis.py runs these algorithms on a verified readback of Neo4j.
// With GDS installed, a historical unweighted undirected projection:
// CALL gds.graph.project('vnbiz-history','VNBusinessEntity',{ALL:{type:'*',orientation:'UNDIRECTED'}});
// CALL gds.wcc.stream('vnbiz-history') YIELD nodeId, componentId RETURN gds.util.asNode(nodeId).name,componentId;
// CALL gds.louvain.stream('vnbiz-history') YIELD nodeId,communityId RETURN gds.util.asNode(nodeId).name,communityId;
