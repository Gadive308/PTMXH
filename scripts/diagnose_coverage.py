"""Measure extraction losses; explicitly quarantine inspected source pages."""
import argparse
import re
from collections import Counter
from vnbizgraph.storage import ROOT, read_json, read_jsonl, save_json, now
from vnbizgraph.entities import plain, strip_refs

TRIGGER = re.compile(r'found|establish|chair|CEO|executive|president|board|subsidiar|acquir|merg|divest|appoint|dismiss|resign|sáng lập|thành lập|chủ tịch|giám đốc|quản trị|công ty con|sở hữu|mua lại|sáp nhập|thoái vốn|bổ nhiệm|miễn nhiệm',re.I)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--development-top',type=int,default=0)
    args=parser.parse_args()
    survey=read_jsonl(ROOT/'data/processed/page_survey.jsonl')
    stats={'measured_at':now(),'raw_pages':len(survey),
           'typed_pages':sum(bool(p['entity_type']) for p in survey),
           'in_scope_source_pages':sum(p['in_scope'] for p in survey),
           'relation_sentences':sum(p['relation_sentences'] for p in survey),
           'candidate_observations':sum(p['candidates'] for p in survey),
           'pages_with_candidates':sum(bool(p['candidates']) for p in survey),
           'scope_type_distribution':dict(Counter(str((p['entity_type'],p['in_scope'])) for p in survey))}
    save_json(ROOT/'results/coverage_funnel.json',stats)
    print(stats,flush=True)
    if not args.development_top:return
    selected=sorted([p for p in survey if p['in_scope']],key=lambda p:p['relation_sentences']+min(p['tables'],3)*3,reverse=True)[:args.development_top]
    manifest=read_json(ROOT/'data/manifests/development-additions.json',{})
    keys=set(manifest.get('page_keys',[]))
    added={f'{p["language"]}:{p["page_id"]}' for p in selected}-keys
    manifest['page_keys']=sorted(keys|added)
    manifest.setdefault('inspection_batches',[]).append({'at':now(),'reason':'Coverage diagnosis: highest relation-sentence/table counts, selected before reading content','page_keys':sorted(added)})
    save_json(ROOT/'data/manifests/development-additions.json',manifest)
    chunks=[]
    for row in selected:
        page=read_json(ROOT/'data/raw'/row['language']/f'{row["page_id"]}.json')
        chunks.append(f'\n### {page["language"]}:{page["page_id"]} {page["title"]}\n{page["revision_url"]}\n')
        chunks.extend(line for line in strip_refs(page['wikitext']).splitlines() if TRIGGER.search(line) or line.startswith(('==','{|','|-','!')))
    (ROOT/'results/coverage_development.txt').write_text('\n'.join(chunks),encoding='utf-8')
    print('Quarantined',len(added),'additional pages before evidence inspection; wrote coverage_development.txt')

if __name__=='__main__':main()
