"""Count named, linked airline partners on the fixed development panel."""
import re
from vnbizgraph.entities import norm, plain, strip_refs
from vnbizgraph.storage import ROOT, read_json, save_json

def main():
    panel=read_json(ROOT/'data/manifests/coverage-trial.json')['pages']
    matches=[]
    for row in panel:
        page=read_json(ROOT/f"data/raw/{row['language']}/{row['page_id']}.json")
        section=''
        declaration=''
        for line in strip_refs(page['wikitext']).splitlines():
            heading=re.fullmatch(r'(={2,6})\s*(.+?)\s*\1',line.strip())
            if heading:
                section=norm(plain(heading[2]))
                declaration=''
                continue
            if section not in ('codeshare agreements','thỏa thuận liên danh','thoả thuận liên danh'):continue
            if not declaration:
                visible=plain(line)
                if re.fullmatch(r'.+? (?:codeshares|has (?:a |an? active )?codeshare agreements?) with the following airlines\s*:',visible,re.I):
                    declaration=line
                continue
            link=re.fullmatch(r'\s*\*\s*\[\[([^|\]:]+)(?:\|[^\]]+)?\]\]\s*',line)
            if link:
                matches.append({'article':page['title'],'partner_title':link[1],'revision':page['revision_url'],'evidence':declaration+'\n'+line})
    pairs={tuple(sorted((norm(r['article']),norm(r['partner_title'])))) for r in matches}
    save_json(ROOT/'results/coverage_trial/codeshare_linked.json',{'observations':matches,'unique_title_pairs':len(pairs),'qualification':'Development measurement; not included in accepted graph.'})
    print(len(matches),'explicit listed observations;',len(pairs),'distinct title pairs')

if __name__=='__main__':main()
