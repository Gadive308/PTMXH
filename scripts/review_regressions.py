"""Revisit only the already-inspected development prose sample."""
import json
from collections import defaultdict
from vnbizgraph.storage import ROOT,read_json,read_jsonl,save_json,now

def check_vietcombank_identity(nodes,edges,evidence):
    bank='wp:en:48594413'
    artist='wp:en:48297732'
    revision=75627658
    observations=[]
    for edge in edges:
        if edge['target']!=bank or edge['type'] not in {'CHAIRPERSON_OF','CEO_OF'}:continue
        refs=[evidence[i] for i in edge['evidence_ids']]
        refs=[ev for ev in refs if ev['language']=='vi' and ev['page_id']==52742 and ev['revision_id']==revision]
        if refs and (edge['source']==artist or nodes[edge['source']]['name']=='Nguyễn Thanh Tùng'):
            observations.append({'edge_id':edge['id'],'person_id':edge['source'],'name':nodes[edge['source']]['name'],
                                 'relation':edge['type'],'bank_id':bank,'evidence_ids':[ev['id'] for ev in refs],
                                 'source':refs[0]['revision_url']})
    officer_ids={item['person_id'] for item in observations}
    passed=(artist not in officer_ids and len(officer_ids)==1 and
            {item['relation'] for item in observations}=={'CHAIRPERSON_OF','CEO_OF'} and
            not any(edge['source']==artist and edge['target']==bank for edge in edges))
    result={'checked_at':now(),'passed':passed,'page_id':52742,'revision_id':revision,
            'scope':'Known development case, verified in the accepted graph','observations':observations}
    save_json(ROOT/'results/alias_identity_regression.json',result)
    if not passed:raise ValueError('Vietcombank development identity check failed')

def main():
    sample=read_json(ROOT/'results/development_text_sample.json')
    nodes={n['id']:n for n in read_jsonl(ROOT/'data/processed/nodes.jsonl')}
    evidence={e['id']:e for e in read_jsonl(ROOT/'data/processed/evidence.jsonl')}
    by_excerpt=defaultdict(list)
    edges=read_jsonl(ROOT/'data/processed/edges.jsonl')
    for edge in edges:
        for eid in edge['evidence_ids']:
            ev=evidence[eid]
            by_excerpt[(ev['language'],ev['page_id'],ev['revision_id'],ev['text'])].append({
                'edge_id':edge['id'],'source':nodes[edge['source']]['name'],'relation':edge['type'],
                'target':nodes[edge['target']]['name'],'method':ev['method'],'attributes':ev['attributes']})
    items=[]
    for i,old in enumerate(sample['items'],1):
        old_ev=old['evidence'][0]
        matched=by_excerpt.get((old_ev['language'],old_ev['page_id'],old_ev['revision_id'],old_ev['text']),[])
        item={'number':i,'old_edge_id':old['edge_id'],'old_triple':[old['source'],old['relation'],old['target']],
              'text':old_ev['text'],'current_observations':matched}
        items.append(item)
        print(json.dumps(item,ensure_ascii=False),flush=True)
    save_json(ROOT/'results/development_regression_recheck.json',{'generated_at':now(),'independent':False,
        'purpose':'Inspect effects of fixes on the previously reviewed development sample; not new Precision estimate',
        'items':items})
    check_vietcombank_identity(nodes,edges,evidence)

if __name__=='__main__':main()
