import json
import csv
from .network_metrics import structural_metrics
import textwrap
from collections import Counter
import networkx as nx
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from .database import connect
from .storage import ROOT, now, save_json, write_jsonl, read_jsonl, digest

def main():
    with connect() as driver,driver.session(database='neo4j') as s:
        nodes=[r.data() for r in s.run('MATCH (n:VNBusinessEntity) RETURN n.id AS id,n.name AS name,labels(n) AS labels,n.snapshot AS snapshot')]
        edges=[r.data() for r in s.run('MATCH (a:VNBusinessEntity)-[r]->(b:VNBusinessEntity) WHERE r.dataset="vnbizgraph" RETURN a.id AS source,b.id AS target,type(r) AS type,r.id AS id,r.snapshot AS snapshot')]
        cypher_degree=[r.data() for r in s.run('MATCH (n:VNBusinessEntity)-[r]-(:VNBusinessEntity) WHERE r.dataset="vnbizgraph" RETURN n.id AS id,n.name AS name,count(r) AS degree ORDER BY degree DESC,name LIMIT 20')]
    records=[read_jsonl(ROOT/f'data/processed/{name}.jsonl') for name in ('nodes','edges','evidence')]
    fingerprint=digest(json.dumps(records,sort_keys=True,ensure_ascii=False))
    assert {r['snapshot'] for r in nodes+edges}=={fingerprint}, 'Neo4j data do not match processed snapshot'
    nodes.sort(key=lambda n:n['id']);edges.sort(key=lambda e:e['id'])
    names={n['id']:n['name'] for n in nodes}
    person_ids={n['id'] for n in nodes if 'Person' in n['labels']}
    directed=nx.DiGraph(); directed.add_nodes_from(names)
    directed.add_edges_from((e['source'],e['target']) for e in edges)
    raw_graph = directed.to_undirected()
    graph = raw_graph.copy()
    graph.remove_edges_from(nx.selfloop_edges(graph))
    components=sorted(nx.connected_components(graph),key=lambda c:(-len(c),sorted(c)))
    communities=nx.community.louvain_communities(graph,seed=20261110) if graph.number_of_edges() else [{n} for n in graph]
    pagerank=nx.pagerank(directed,alpha=.85,max_iter=1000) if len(graph) else {}
    ranking=[{'id':n,'name':names[n],'pagerank':v,'neighbors':graph.degree(n)} for n,v in sorted(pagerank.items(),key=lambda x:-x[1])[:20]]
    path=[]
    if components and len(components[0])>=2:
        sub=graph.subgraph(components[0]); start=sorted(sub)[0]
        far=max(nx.single_source_shortest_path_length(sub,start),key=lambda n:nx.shortest_path_length(sub,start,n))
        end=max(nx.single_source_shortest_path_length(sub,far),key=lambda n:nx.shortest_path_length(sub,far,n))
        path=nx.shortest_path(sub,far,end)
    neo_path=None
    if path:
        with connect() as driver,driver.session(database='neo4j') as s:
            row=s.run('MATCH (a:VNBusinessEntity {id:$a}),(b:VNBusinessEntity {id:$b}) MATCH p=shortestPath((a)-[*..30]-(b)) WHERE all(r IN relationships(p) WHERE r.dataset="vnbizgraph") AND all(n IN nodes(p) WHERE n:VNBusinessEntity) RETURN [n IN nodes(p)|n.name] AS names,length(p) AS hops',a=path[0],b=path[-1]).single()
            neo_path=row.data() if row else None
    result={'generated_at':now(),'snapshot':fingerprint,'source':'read back from running Neo4j', 'projection':{'edges':'all accepted relation types','time':'historical aggregate; not a simultaneous present-day network','components_communities_paths':'undirected, parallel relation types collapse to one adjacency','pagerank':'directed according to stored relation direction, unweighted; not interpreted as economic power','derived_edges_counted_in_dataset':False},
            'nodes':len(nodes),'edges':len(edges),'simple_directed_edges':directed.number_of_edges(),'undirected_adjacencies':graph.number_of_edges(),
            'components':len(components),'component_sizes':[len(c) for c in components],
            'communities':len(communities),'community_sizes':sorted([len(c) for c in communities],reverse=True),
            'top_degree_neo4j':cypher_degree,'top_pagerank':ranking,'example_path':[names[n] for n in path],'neo4j_shortest_path':neo_path}
    print("Computing structural metrics...", flush=True)

    structural, node_metrics = structural_metrics(
        raw_graph, communities
    )

    result["structural_metrics"] = structural
    result["projection"]["components_communities_paths"] += (
        "; self-loops excluded"
    )

    ranked_ids = sorted(
        pagerank,
        key=lambda n: (-pagerank[n], n),
    )

    node_rows = [
        {
            "id": n,
            "name": names[n],
            "type": (
                "Person"
                if n in person_ids
                else "Organization"
            ),
            "pagerank": pagerank[n],
            "rank": rank,
            **node_metrics[n],
        }
        for rank, n in enumerate(ranked_ids, start=1)
    ]

    assert len(node_rows) == len(nodes)
    assert abs(sum(pagerank.values()) - 1.0) < 1e-8
    assert sum(map(len, communities)) == len(nodes)

    result["top_pagerank_person"] = [
        r for r in node_rows
        if r["type"] == "Person"
    ][:20]

    result["top_pagerank_organization"] = [
        r for r in node_rows
        if r["type"] == "Organization"
    ][:20]

    save_json(
        ROOT / "results/network_analysis.json",
        result,
    )

    save_json(
        ROOT / "results/node_metrics.json",
        {
            "snapshot": fingerprint,
            "nodes": node_rows,
        },
    )

    with open(
        ROOT / "results/node_metrics.csv",
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(node_rows[0])
        )
        writer.writeheader()
        writer.writerows(node_rows)

    print("Structural metrics completed.", flush=True)
    write_jsonl(ROOT/'results/community_membership.jsonl',[{'id':n,'name':names[n],'community':i} for i,c in enumerate(communities) for n in sorted(c)])
    out=ROOT/'results/figures'; out.mkdir(parents=True,exist_ok=True)
    fig,ax=plt.subplots(figsize=(9,5)); counts=Counter(e['type'] for e in edges)
    ax.barh(list(counts),list(counts.values()),color='#155e75'); ax.set_xlabel('Accepted unique edges (rule based, unreviewed)'); ax.set_title('Observed relation distribution'); fig.tight_layout(); fig.savefig(out/'relation_distribution.png',dpi=170); plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,6)); top=cypher_degree[:12]
    ax.barh([textwrap.fill(r['name'],width=42) for r in top][::-1],[r['degree'] for r in top][::-1],color='#0369a1'); ax.set_xlabel('Incident accepted relationships'); ax.set_title('Highest degree: historical aggregate'); fig.tight_layout(); fig.savefig(out/'top_degree.png',dpi=170); plt.close(fig)
    if components:
        sub=graph.subgraph(components[0]); fig,ax=plt.subplots(figsize=(12,9))
        pos=nx.spring_layout(sub,seed=20261110)
        labeled=set(sub) if len(sub)<=30 else set(sorted(sub,key=lambda n:(-sub.degree(n),n))[:10])
        nx.draw_networkx(sub,pos,ax=ax,labels={n:textwrap.fill(names[n],width=28) for n in labeled},node_size=[min(650,45+20*sub.degree(n)) for n in sub],font_size=8,width=.7,node_color=['#f59e0b' if n in person_ids else '#0891b2' for n in sub],edge_color='#94a3b8')
        ax.legend(handles=[Patch(color='#f59e0b',label='Person'),Patch(color='#0891b2',label='Organization')],loc='upper right')
        ax.set_title(f'Largest connected component: {len(sub)} entities — historical aggregate'); ax.axis('off'); fig.tight_layout(); fig.savefig(out/'largest_component.png',dpi=170); plt.close(fig)
    print(json.dumps({k:result[k] for k in ('nodes','edges','components','communities','example_path')},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
