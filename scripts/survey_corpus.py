import re
from collections import Counter
from vnbizgraph.collect import load_pages
from vnbizgraph.entities import classify, infoboxes, norm
from vnbizgraph.storage import ROOT, read_json, save_json, write_jsonl

def main():
    pilot=set(read_json(ROOT/'data/manifests/pilot-pages.json'))
    pages=load_pages(); rows=[]
    fields=Counter(); sections=Counter(); industries=Counter()
    for p in pages:
        boxes=infoboxes(p)
        names=[norm(str(x.name)) for b in boxes for x in b.params]
        headings=re.findall(r'^==+\s*(.+?)\s*==+\s*$',p['wikitext'],re.M)
        row={'language':p['language'],'page_id':p['page_id'],'title':p['title'],'pilot':f'{p["language"]}:{p["page_id"]}' in pilot,
             'type':classify(p),'infobox_fields':names,'sections':headings,'table_count':len(re.findall(r'\{\|',p['wikitext'])),
             'table_rows':len(re.findall(r'^\|-',p['wikitext'],re.M))}
        rows.append(row)
        if row['pilot']:
            fields.update(names);sections.update(headings)
            for b in boxes:
                for param in b.params:
                    if norm(str(param.name)) in ('industry','ngành nghề','lĩnh vực'):industries[str(param.value).strip()]+=1
    write_jsonl(ROOT/'results/corpus_survey.jsonl',rows)
    save_json(ROOT/'results/survey_summary.json',{'pages':len(rows),'pilot_pages':sum(r['pilot'] for r in rows),
        'pilot_types':dict(Counter(str(r['type']) for r in rows if r['pilot'])),
        'pilot_infobox_field_counts':dict(fields),'pilot_sections':dict(sections), 'pilot_industry_fields':dict(industries),
        'pilot_tables':sum(r['table_count'] for r in rows if r['pilot']), 'pilot_table_rows':sum(r['table_rows'] for r in rows if r['pilot']),
        'all_tables':sum(r['table_count'] for r in rows),'all_table_rows':sum(r['table_rows'] for r in rows)})
    print('Surveyed',len(rows),'raw pages')

if __name__=='__main__':main()
