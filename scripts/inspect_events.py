"""Development-only predicate diagnostics; no evaluation evidence is read."""
import re
import mwparserfromhell as mw
from collections import Counter
from vnbizgraph.storage import ROOT,read_json,write_jsonl
from vnbizgraph.entities import plain,strip_refs

def main():
    keys=set(read_json(ROOT/'data/manifests/pilot-pages.json',[]))|set(read_json(ROOT/'data/manifests/development-additions.json',{}).get('page_keys',[]))
    triggers={'appointment':r'bổ nhiệm|appointed','dismissal':r'miễn nhiệm|dismissed|removed as','resignation':r'từ chức|từ nhiệm|resigned','merger':r'sáp nhập|merged','divestment':r'thoái vốn|rút vốn|divest','acquisition':r'mua lại|acquired|acquisition'}
    rows=[]
    for key in sorted(keys):
        lang,pid=key.split(':');page=read_json(ROOT/'data/raw'/lang/f'{pid}.json')
        if not page:continue
        code=mw.parse(strip_refs(page['wikitext']))
        for t in list(code.filter_templates(recursive=False)):
            try:code.remove(t)
            except ValueError:pass
        raw=re.split(r'\n==\s*(?:References|External links|Bibliography|Tham khảo|Chú thích|Liên kết ngoài)\s*==',str(code),flags=re.I)[0]
        for si,sentence in enumerate(re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-ỴĐ\[\d\x27])|\n+',raw)):
            types=[kind for kind,pat in triggers.items() if re.search(pat,sentence,re.I)]
            text=plain(sentence)
            if types and len(text)<1800:rows.append({'page_key':key,'title':page['title'],'types':types,'locator':si,'raw':sentence,'text':text,'revision_url':page['revision_url']})
    write_jsonl(ROOT/'results/development_events.jsonl',rows)
    print(Counter(t for r in rows for t in r['types']))
    for typ in triggers:
        print('\n'+typ.upper())
        for row in sorted([r for r in rows if typ in r['types']],key=lambda r:len(r['text']))[:12]:print(row['title']+' | '+row['text'])

if __name__=='__main__':main()
