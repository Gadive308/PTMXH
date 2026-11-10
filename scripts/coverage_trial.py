"""Select development sources using metadata, then inventory table and list contexts."""
import re
from collections import Counter
from vnbizgraph.storage import ROOT, now, read_json, read_jsonl, save_json
from vnbizgraph.entities import norm, plain, strip_refs

OUT=ROOT/'results/coverage_trial'
SELECTION=ROOT/'data/manifests/coverage-trial.json'

def page_key(row):
    return f"{row['language']}:{row['page_id']}"

def select():
    if SELECTION.exists():return read_json(SELECTION)
    processed=ROOT/'data/processed'
    survey=read_jsonl(processed/'page_survey.jsonl')
    revisions={page_key(p):p for p in read_json(processed/'input_snapshot.json')['pages']}
    evs={r['id']:page_key(r) for r in read_jsonl(processed/'evidence.jsonl')}
    edges=read_jsonl(processed/'edges.jsonl')
    holdout={evs[i] for e in edges if e['split']=='evaluation' for i in e['evidence_ids']}
    held_titles={(p['language'],norm(p['title'])) for p in survey if page_key(p) in holdout}
    dev_path=ROOT/'data/manifests/development-additions.json'
    additions=read_json(dev_path)
    dev=set(read_json(ROOT/'data/manifests/pilot-pages.json'))|set(additions['page_keys'])
    focused=re.compile('danh sách (?:công ty|ngân hàng|doanh nghiệp|tỷ phú)|sở giao dịch chứng khoán|^(?:Hanoi|Ho Chi Minh City) Stock Exchange|^(?:List of (?:companies of|banks in) Vietnam)$',re.I)
    pool=[r for r in survey if page_key(r) not in holdout and (page_key(r) in dev or (not r['candidates'] and focused.search(r['title'])))]
    pool.sort(key=lambda r:(-int(bool(focused.search(r['title']))),-(r['relation_sentences']+3*min(5,r['tables'])),page_key(r)))
    selected=[]
    for row in pool:
        r=revisions[page_key(row)]
        p=read_json(ROOT/f"data/raw_revisions/{r['language']}/{r['page_id']}-{r['revision_id']}.json")
        if any((link['lang'],norm(link.get('title',link.get('*','')))) in held_titles for link in p['langlinks']):continue
        selected.append(r)
        if len(selected)==160:break
    keys={page_key(r) for r in selected}
    assert not holdout&keys and len(keys)==160
    new=sorted(keys-dev)
    additions['page_keys']=sorted(set(additions['page_keys'])|set(new))
    additions.setdefault('inspection_batches',[]).append({'at':now(),'page_keys':new,'reason':'Dense-source trial; selected before inspection. No baseline held-out evidence or interlanguage counterpart.'})
    save_json(dev_path,additions)
    baseline=[e for e in edges if any(evs[i] in keys for i in e['evidence_ids'])]
    result={'created_at':now(),'selection':'Fixed 160 development pages ranked on structural counts or corporate-list/exchange titles. Excludes held-out evidence pages and interlanguage counterparts.',
            'newly_designated_development':new,'pages':selected,'baseline_edges':len(baseline),
            'baseline_incident_nodes':len({e[k] for e in baseline for k in ('source','target')}),
            'baseline_holdout_edges':sum(e['split']=='evaluation' for e in edges)}
    save_json(SELECTION,result)
    return result

def main():
    selected=select()
    contexts=[];signal=Counter()
    for r in selected['pages']:
        p=read_json(ROOT/f"data/raw_revisions/{r['language']}/{r['page_id']}-{r['revision_id']}.json")
        text=strip_refs(p['wikitext'])
        heads=[];section='';table=None
        for i,line in enumerate(text.splitlines()):
            h=re.match(r'^(={2,6})\s*(.*?)\s*\1\s*$',line)
            if h:
                level=len(h[1])
                heads=[(k,v) for k,v in heads if k<level]+[(level,plain(h[2]))]
                section=' / '.join(v for _,v in heads)
            if line.startswith('{|'):
                table={'page':page_key(r),'title':p['title'],'revision':p['revision_url'],'line':i,'section':section,'headers':[],'rows':0}
                contexts.append(table)
            elif table is not None:
                if line.startswith('|}'):table=None
                elif line.startswith('|-'):table['rows']+=1
                elif line.startswith('!') and len(table['headers'])<10:table['headers'].append(plain(line.strip('! '))[:180])
            if re.match(r'^\s*[*#]',line) and re.search(r'công ty con|công ty thành viên|subsidiar|cổ đông|lãnh đạo|board of directors|ban điều hành|hội đồng quản trị|giám đốc',section,re.I):
                signal[(page_key(r),section)]+=1
    save_json(OUT/'structures.json',{'tables':contexts,'role_and_corporate_lists':[{'page':p,'section':s,'items':v} for (p,s),v in signal.most_common()]})
    print('Sources',len(selected['pages']),'baseline edges',selected['baseline_edges'],'baseline nodes',selected['baseline_incident_nodes'],'tables',len(contexts),'list sections',len(signal))

if __name__=='__main__':main()
