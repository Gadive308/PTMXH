import argparse
import csv
import html
import json
import math
import random
from pathlib import Path
from collections import defaultdict
from .storage import ROOT, now, read_jsonl, save_json

FIELDS=['edge_id','sample_group','source','relation','target','event_year','evidence','revision_urls','correct','reason','corrected_source','corrected_relation','corrected_target','corrected_attributes','reviewer','reviewed_at']

def wilson(success,total,z=1.959963984540054):
    if not total: return None
    p=success/total; denominator=1+z*z/total
    center=(p+z*z/(2*total))/denominator
    half=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/denominator
    return [max(0,center-half),min(1,center+half)]

def prepare():
    nodes={n['id']:n for n in read_jsonl(ROOT/'data/processed/nodes.jsonl')}
    edges=read_jsonl(ROOT/'data/processed/edges.jsonl')
    evidence={e['id']:e for e in read_jsonl(ROOT/'data/processed/evidence.jsonl')}
    population=[e for e in edges if e['split']=='evaluation']
    rng=random.Random(20261110)
    sample=rng.sample(sorted(population,key=lambda e:e['id']),min(450,len(population)))
    selected={e['id'] for e in sample}
    by_type=defaultdict(list)
    for edge in population: by_type[edge['type']].append(edge)
    supplements=[]
    for typ,pool in by_type.items():
        shortage=max(0,10-sum(e['type']==typ for e in sample))
        available=[e for e in pool if e['id'] not in selected]
        supplements.extend(rng.sample(available,min(shortage,len(available))))
    rows=[]
    for group,items in [('overall',sample),('rare_supplement',supplements)]:
        for e in items:
            evs=[evidence[i] for i in e['evidence_ids']]
            row=dict.fromkeys(FIELDS,'')
            row.update(edge_id=e['id'],sample_group=group,source=nodes[e['source']]['name'],relation=e['type'],target=nodes[e['target']]['name'],event_year=e['event_year'] or '',
                       evidence=json.dumps([{'text':v['text'],'locator':v['locator'],'attributes':v['attributes'],'method':v['method']} for v in evs],ensure_ascii=False),revision_urls='\n'.join(sorted({v['revision_url'] for v in evs})))
            rows.append(row)
    out=ROOT/'data/evaluation';out.mkdir(parents=True,exist_ok=True)
    with (out/'review_sample.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader();writer.writerows(rows)
    payload=json.dumps(rows,ensure_ascii=False).replace('</','<\\/')
    page='''<!doctype html><html lang="vi"><meta charset="utf-8"><title>Kiểm duyệt quan hệ Wikipedia</title>
<style>body{font:16px system-ui;background:#f1f5f9;color:#0f172a;margin:2rem auto;max-width:1000px}button,select,input,textarea{font:inherit;padding:.5rem;margin:.3rem}article{background:white;padding:1.5rem;margin:1rem 0;border-radius:10px}pre{white-space:pre-wrap}textarea{width:90%}.warn{background:#fef3c7;padding:1rem}a{color:#0369a1}</style>
<h1>Kiểm duyệt quan hệ</h1><p class="warn">Chưa xác nhận Precision độc lập. Nhãn phải do người kiểm tra điền. Đúng chỉ khi nguồn, loại, đích, chiều và mọi thuộc tính xuất ra đều khớp bằng chứng Wikipedia. Mở liên kết phiên bản để xem ngữ cảnh; không dùng nguồn tham khảo bên ngoài.</p>
<label>Người kiểm tra <input id="reviewer"></label><button id="export">Tải CSV nhãn</button><p id="count"></p><main id="list"></main>
<script>const rows=PAYLOAD;const fields=FIELDS;const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
document.querySelector('#count').textContent=rows.length+' cạnh; overall là mẫu chính, rare_supplement chỉ bổ sung theo loại.';
document.querySelector('#list').innerHTML=rows.map((r,i)=>`<article><small>${i+1} · ${esc(r.sample_group)} · ${esc(r.edge_id)}</small><h2>${esc(r.source)} → ${esc(r.relation)} → ${esc(r.target)}</h2><pre>${esc(JSON.stringify(JSON.parse(r.evidence),null,2))}</pre>${r.revision_urls.split('\\n').map(u=>`<a target="_blank" rel="noopener" href="${esc(u)}">Phiên bản Wikipedia</a>`).join(' · ')}<p><select data-i="${i}" data-k="correct"><option value="">Chưa kiểm tra</option><option value="1">Đúng toàn bộ</option><option value="0">Sai ít nhất một thành phần</option></select></p>${['reason','corrected_source','corrected_relation','corrected_target','corrected_attributes'].map(k=>`<label>${k}<input data-i="${i}" data-k="${k}"></label>`).join('')}</article>`).join('');
document.addEventListener('change',e=>{if(e.target.dataset.i!==undefined){const r=rows[+e.target.dataset.i];r[e.target.dataset.k]=e.target.value;r.reviewer=document.querySelector('#reviewer').value;r.reviewed_at=new Date().toISOString();}});
document.querySelector('#export').onclick=()=>{const q=v=>'"'+String(v??'').replaceAll('"','""')+'"';const csv='\\ufeff'+[fields.map(q).join(','),...rows.map(r=>fields.map(k=>q(r[k])).join(','))].join('\\r\\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.download='review_labels.csv';a.click();};</script></html>'''.replace('FIELDS',json.dumps(FIELDS)).replace('PAYLOAD',payload)
    (out/'review.html').write_text(page,encoding='utf-8')
    manifest={'generated_at':now(),'seed':20261110,'development_exclusion':'Any edge with evidence from a pilot source entity or a source in development-additions.json (including linked other-language articles) is development. This is the remaining holdout after development, not a third-party blind benchmark.',
              'evaluation_population':len(population),'overall_sample':len(sample),'requested_sample':450,'rare_supplement':len(supplements),'selection':'simple random sampling without replacement, only held-out edges','independent_precision':None,'status':'chưa xác nhận Precision độc lập'}
    save_json(out/'sample_manifest.json',manifest)
    save_json(ROOT/'results/precision.json',{'status':'chưa xác nhận Precision độc lập','precision':None,'human_labels':0})
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

def score(path,sample_path=None,output_path=None):
    with open(path,encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    sample=Path(sample_path) if sample_path else ROOT/'data/evaluation/review_sample.csv'
    expected={r['edge_id']:r for r in csv.DictReader(sample.open(encoding='utf-8-sig',newline=''))}
    seen=set()
    for r in rows:
        if r['edge_id'] in seen or r['edge_id'] not in expected: raise ValueError('Duplicate or unknown edge ID')
        seen.add(r['edge_id'])
        original=expected[r['edge_id']]
        for key in ('sample_group','source','relation','target','event_year','evidence','revision_urls'):
            if r[key]!=original[key]: raise ValueError(f'Modified evaluation item: {r["edge_id"]} {key}')
        if r['correct'] not in ('','0','1'): raise ValueError('Labels must be blank, 0 or 1')
        if r['correct'] and not r['reviewer'].strip(): raise ValueError('Reviewer is required for a human label')
    labeled=[r for r in rows if r['correct'] in ('0','1')]
    overall=[r for r in labeled if r['sample_group']=='overall']
    def metrics(items):
        n=len(items); good=sum(int(r['correct']) for r in items)
        return {'labeled':n,'correct':good,'precision':good/n if n else None,'wilson_95':wilson(good,n)}
    result={'generated_at':now(),'sample_source':str(sample.resolve()),'status':'human labels supplied; reviewer independence must be documented' if overall else 'chưa xác nhận Precision độc lập',
            'overall':metrics(overall),'complete_overall_sample':len(overall)==sum(r['sample_group']=='overall' for r in expected.values()),
            'warning':'Partial labels may be biased. Supplements are excluded from overall precision. Wilson is a binomial interval without finite-population correction.',
            'by_type_overall':{t:metrics([r for r in overall if r['relation']==t]) for t in sorted({r['relation'] for r in overall})},
            'by_type_supplement_only':{t:metrics([r for r in labeled if r['relation']==t and r['sample_group']=='rare_supplement']) for t in sorted({r['relation'] for r in labeled})}}
    output=Path(output_path) if output_path else (sample.with_name('precision.json') if sample_path else ROOT/'results/precision.json')
    save_json(output,result);print(json.dumps(result,ensure_ascii=False,indent=2))

def main():
    p=argparse.ArgumentParser();p.add_argument('--labels');p.add_argument('--sample');p.add_argument('--output');a=p.parse_args()
    score(a.labels,a.sample,a.output) if a.labels else prepare()

if __name__=='__main__': main()
