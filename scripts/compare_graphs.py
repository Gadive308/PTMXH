"""Compare two persisted extractions without inspecting independent review examples."""
import argparse
from collections import Counter
from vnbizgraph.storage import ROOT, read_jsonl, save_json


def partition(edges):
    return {
        'edges': len(edges),
        'nodes': len({e[k] for e in edges for k in ('source', 'target')}),
        'relation_types': dict(sorted(Counter(e['type'] for e in edges).items())),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('before')
    parser.add_argument('after')
    parser.add_argument('output')
    args = parser.parse_args()
    report = {}
    graph_ids = []
    for side in ('before', 'after'):
        directory = ROOT / getattr(args, side)
        edges = read_jsonl(directory / 'edges.jsonl')
        evidence = {e['id']: e for e in read_jsonl(directory / 'evidence.jsonl')}
        history = {i for i, e in evidence.items() if 'as_of_revision_timestamp' in e['attributes']}
        report[side] = {
            'path': getattr(args, side),
            'total': partition(edges),
            'core': partition([e for e in edges if e['type'] not in ('LISTED_ON', 'MEMBER_COMPANY_OF','CODESHARES_WITH')]),
            'codeshares': partition([e for e in edges if e['type']=='CODESHARES_WITH']),
            'listing': partition([e for e in edges if e['type'] == 'LISTED_ON']),
            'membership': partition([e for e in edges if e['type'] == 'MEMBER_COMPANY_OF']),
            'with_history': sum(bool(history.intersection(e['evidence_ids'])) for e in edges),
            'history_only': sum(bool(e['evidence_ids']) and history.issuperset(e['evidence_ids']) for e in edges),
        }
        graph_ids.append({e['id'] for e in edges})
    before, after = graph_ids
    report.update(added_edge_ids=len(after-before), removed_edge_ids=len(before-after), net_edges=len(after)-len(before))
    save_json(ROOT / args.output, report)
    for side in ('before', 'after'):
        print(side, {k:(v['nodes'],v['edges']) for k,v in report[side].items() if isinstance(v,dict)})
    print('Net edges:', report['net_edges'])


if __name__ == '__main__':
    main()
