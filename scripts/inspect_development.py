"""Development inspection only; never inspect held-out evaluation sentences."""
import json
import re
import sys
from vnbizgraph.storage import ROOT, read_json, save_json
from vnbizgraph.collect import load_pages
from vnbizgraph.entities import plain, strip_refs
sys.stdout.reconfigure(encoding='utf-8')
keys=set(read_json(ROOT/'data/manifests/pilot-pages.json'))
result=[]
for p in load_pages():
    if f'{p["language"]}:{p["page_id"]}' not in keys: continue
    for s in re.split(r'(?<=[.!?])\s+|\n+',strip_refs(p['wikitext'])):
        if s.strip().startswith('|'): continue
        if re.search(r'acquir|merged|divested|appointed|dismissed|mua lại|sáp nhập|thoái vốn|bổ nhiệm|miễn nhiệm|thành viên.*quản trị',s,re.I):
            result.append({'page':p['title'],'sentence':plain(s)[:800]})
save_json(ROOT/'results/development_sentences.json',result)
print(json.dumps(result[:60],ensure_ascii=False,indent=2))
