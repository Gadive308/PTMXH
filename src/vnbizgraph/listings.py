"""Corporate listings with explicit issuer, ticker and named exchange."""
import re
from collections import defaultdict
from .entities import plain,norm,exchange_codes
from .mentions import clean_name,name_key,resolve_mention
from .tables import table_rows

def extract_listings(ex,page,subject,tables,intro):
    handled=set()
    if not tables or not re.search(r'niêm yết|listed (?:on|at)',plain(intro),re.I):return handled
    venues=defaultdict(set)
    for eid,title,_ in ex.index.linked_entities(page['language'],intro):
        target=ex.index.by_title.get((page['language'],norm(title)))
        if not eid or not target:continue
        for alias in exchange_codes(target):venues[alias.upper()].add((eid,target['revision_url']))
    if not venues:return handled
    groups=defaultdict(list)
    for ti,table in enumerate(tables):
        rows=table_rows(table)
        if not rows:continue
        headers=[norm(plain(c.raw)) for c in rows[0]]
        def column(names):
            matches=[i for i,h in enumerate(headers) if h in names]
            return matches[0] if len(matches)==1 else None
        ci=column({'ck','mã','mã ck','mã chứng khoán','ticker','symbol'})
        ni=column({'tên công ty','tên tiếng việt','company','company name'})
        vi=column({'sàn','sàn giao dịch','exchange','stock exchange'})
        di=column({'ngày tham gia','listing date'})
        if None in (ci,ni,vi):continue
        handled.add(ti)
        for ri,row in enumerate(rows[1:],1):
            if len(row)!=len(headers):continue
            ticker=plain(row[ci].raw).strip()
            venue=plain(row[vi].raw).strip().upper()
            if len(venues.get(venue,()))!=1 or not re.fullmatch('[A-Z0-9]{2,7}',ticker):continue
            dest,revision=next(iter(venues[venue]))
            raw_name=row[ni].raw
            name=clean_name(raw_name)
            if not re.match(r'^(?:tổng công ty|công ty|ngân hàng|tập đoàn|CTCP)\b',name,re.I):continue
            groups[(dest,ticker)].append((name,raw_name,venue,revision,ti,ri,plain(row[di].raw) if di is not None else None))
    for (dest,ticker),observations in groups.items():
        if len({name_key(row[0]) for row in observations})!=1:continue
        for name,raw_name,venue,revision,ti,ri,date in observations:
            loc=f'table.{ti}.row.{ri}'
            issuer=resolve_mention(ex.index,page,raw_name,'Organization',subject,loc,typed_slot=True,issuer_cell=True)
            evidence=f'Mã: {ticker}\nTên công ty: {raw_name.strip()}\nSàn: {venue}'
            if date:evidence+='\nNgày tham gia: '+date
            ex.propose(page,issuer,'LISTED_ON',dest,evidence,'table_header',loc,
                       extra={'ticker':ticker,'exchange_code':venue,'exchange_revision':revision,'listing_date_text':date or None,'temporal_status':'unspecified_at_revision'})
    return handled
