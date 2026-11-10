"""Synthetic unit fixtures ONLY. Never included in research data."""
import pytest
from vnbizgraph.entities import EntityIndex
from vnbizgraph.extract import Extractor
from vnbizgraph.evaluate import wilson

@pytest.fixture(autouse=True)
def isolate_test_metadata(tmp_path,monkeypatch):
    import vnbizgraph.entities as entities
    import vnbizgraph.extract as extraction
    monkeypatch.setattr(entities,'ROOT',tmp_path)
    monkeypatch.setattr(extraction,'ROOT',tmp_path)

def page(title,pid,body,typ='company',lang='en',ll=None):
    return {'title':title,'page_id':pid,'language':lang,'wikitext':'{{Infobox '+typ+'}}\n'+body,
            'categories':['Category:Companies of Vietnam'] if typ=='company' else ['Category:Vietnamese businesspeople'],
            'langlinks':ll or [],'revision_id':pid*100,'retrieved_at':'2026-11-10T00:00:00Z','url':f'https://{lang}.wikipedia.org/wiki/{title}',
            'revision_url':f'https://{lang}.wikipedia.org/w/index.php?oldid={pid*100}'}

def extract(body):
    pages=[page('Alpha',1,body),page('Beta',2,''),page('Alex Nguyen',3,'','person')]
    ex=Extractor(EntityIndex(pages)); ex.prose(pages[0],'wp:en:1');return list(ex.edges.values()),ex

@pytest.mark.parametrize('body',[
    'In 2020, [[Alpha]] planned to acquire [[Beta]].',
    'In 2020, [[Alpha]] did not acquire [[Beta]].',
    '[[Alpha]] and [[Beta]] were mentioned together.',
    '[[Alex Nguyen]] is director of [[Alpha]].',
    '[[Alpha]] acquired [[Beta]].',
    'In 2020, [[Alpha]] merged with [[Beta]].',
])
def test_unsafe_ambiguity_not_accepted(body):
    assert not extract(body)[0]

@pytest.mark.parametrize('body,rel,source,target',[
    ('In 2020, [[Alpha]] acquired [[Beta]].','ACQUIRED','wp:en:1','wp:en:2'),
    ('In 2020, [[Alpha]] was merged into [[Beta]].','MERGED_INTO','wp:en:1','wp:en:2'),
    ('[[Alpha]] was founded by [[Alex Nguyen]].','FOUNDED','wp:en:3','wp:en:1'),
    ('[[Alex Nguyen]] is CEO of [[Alpha]].','CEO_OF','wp:en:3','wp:en:1'),
    ('[[Alex Nguyen]] was chairman of [[Alpha]].','CHAIRPERSON_OF','wp:en:3','wp:en:1'),
    ('[[Alpha]] is a subsidiary of [[Beta]].','SUBSIDIARY_OF','wp:en:1','wp:en:2'),
    ('In 2020, [[Alpha]] appointed [[Alex Nguyen]] as CEO.','APPOINTED','wp:en:1','wp:en:3'),
    ('In 2020, [[Alpha]] dismissed [[Alex Nguyen]] as CEO.','DISMISSED','wp:en:1','wp:en:3'),
    ('In 2020, [[Alpha]] acquired a 20% stake in [[Beta]].','ACQUIRED_STAKE_IN','wp:en:1','wp:en:2'),
    ('In 2020, [[Alpha]] divested a 40% share in [[Beta]].','DIVESTED','wp:en:1','wp:en:2'),
    ('[[Alex Nguyen]] resigned from [[Alpha]] in 2020.','RESIGNED_FROM','wp:en:3','wp:en:1'),
])
def test_direction(body,rel,source,target):
    edges,_=extract(body); assert len(edges)==1
    assert (edges[0]['type'],edges[0]['source'],edges[0]['target'])==(rel,source,target)

def test_historical_not_current():
    edges,ex=extract('[[Alex Nguyen]] was chairman of [[Alpha]].')
    assert ex.evidence[edges[0]['evidence_ids'][0]]['attributes']['temporal_status']=='historical'

def test_deduplicate_same_fact_preserves_evidence():
    edges,ex=extract('[[Alex Nguyen]] is CEO of [[Alpha]].\n[[Alex Nguyen]] was CEO of [[Alpha]].')
    assert len(edges)==1
    # Two NLP methods may preserve separate observations of one excerpt.
    assert len({ex.evidence[i]['raw_excerpt'] for i in edges[0]['evidence_ids']})==2

def test_events_distinct_only_with_dates():
    edges,_=extract('In 2020, [[Alpha]] acquired [[Beta]].\nIn 2021, [[Alpha]] acquired [[Beta]].')
    assert len(edges)==2

def test_language_link_merge_not_name_similarity():
    a=page('Alpha',1,'',ll=[{'lang':'vi','title':'An Pha'}]); b=page('An Pha',2,'',lang='vi')
    c=page('Alex Nguyen (banker)',4,'','person');d=page('Alex Nguyen (entrepreneur)',5,'','person')
    index=EntityIndex([a,b,c,d]); assert len(index.entities)==3
    assert index.page_entity[('en',1)]==index.page_entity[('vi',2)]

def test_incompatible_types_not_merged():
    a=page('Alpha',1,'',ll=[{'lang':'vi','title':'Alpha'}]); b=page('Alpha',2,'','person',lang='vi')
    assert len(EntityIndex([a,b]).entities)==2

def test_wilson_known_case():
    low,high=wilson(95,100); assert .88<low<.9 and .97<high<.99
    assert wilson(0,0) is None

def test_parent_field_minority_shareholders_not_subsidiary():
    p=page('Alpha',1,'');p['wikitext']='{{Infobox company|parent=[[Beta]] (5.62%)}}'
    index=EntityIndex([p,page('Beta',2,'')]);ex=Extractor(index)
    from vnbizgraph.entities import infoboxes
    ex.structured(p,'wp:en:1',infoboxes(p)[0])
    assert not ex.edges and ex.candidates[0]['reason']=='parent_field_lists_shareholders_without_control'

def test_ceo_of_other_company_in_key_people_not_accepted():
    p=page('Alpha',1,'');p['wikitext']='{{Infobox company|key_people=[[Alex Nguyen]] (Founder & CEO Other Coffee, Co-founder Alpha)}}'
    index=EntityIndex([p,page('Alex Nguyen',3,'','person')]);ex=Extractor(index)
    from vnbizgraph.entities import infoboxes
    ex.structured(p,'wp:en:1',infoboxes(p)[0]); assert not ex.edges

def test_visible_list_template_evidence():
    from vnbizgraph.entities import plain
    assert 'Beta' in plain('{{ubl|[[Beta]]|[[Gamma]]}}')

def test_collector_skips_invalid_api_title_and_records_reason(tmp_path,monkeypatch):
    import vnbizgraph.collect as collect
    from vnbizgraph.storage import read_json
    monkeypatch.setattr(collect,'ROOT',tmp_path)
    client=collect.WikiClient(delay=0)
    value={'_retrieved_at':'2026-11-10T00:00:00Z','query':{'pages':[
        {'ns':0,'title':'Air France{{endash}}KLM','invalid':True,'invalidreason':'Invalid title'},
        {'ns':0,'title':'Missing Company','missing':True},
        {'pageid':1,'ns':0,'title':'Alpha','revisions':[{'revid':100,'timestamp':'2026-11-10T00:00:00Z','slots':{'main':{'content':'Example'}}}]}]}}
    monkeypatch.setattr(client,'get',lambda *a,**k:value)
    assert client.fetch('en',['Air France{{endash}}KLM','Missing Company','Alpha'])==1
    record=read_json(next((tmp_path/'data/manifests/requests').glob('*.json')))
    assert record['invalid_titles'][0]['title']=='Air France{{endash}}KLM'
    assert record['missing_titles']==['Missing Company']
    assert record['state']=='complete' and record['completed_at']
    assert read_json(tmp_path/'data/raw/en/1.json')['revision_id']==100

def test_central_bank_not_counted_as_company():
    from vnbizgraph.entities import classify
    p=page('Central Bank',9,'');p['categories']=['Category:Central banks']
    assert classify(p) is None

def test_asset_purchase_not_company_acquisition():
    assert not extract("In 2020, [[Alpha]] acquired [[Beta]]'s factory.")[0]

def test_unlinked_homonym_is_not_resolved_but_explicit_link_is():
    a=page('Alex Nguyen',3,'','person');b=page('Alex Nguyen (entrepreneur)',4,'','person')
    index=EntityIndex([a,b]); assert not index.mark('en','Alex Nguyen is CEO')[1]
    assert index.mark('en','[[Alex Nguyen]] is CEO')[1][0][2]=='wp:en:3'

def test_airline_name_is_not_negation():
    from vnbizgraph.extract import BLOCK
    assert not BLOCK.search('Tổng công ty Hàng không Việt Nam')
    assert BLOCK.search('A không mua lại B')

def test_collector_rejects_other_data_hosts():
    from vnbizgraph.collect import WikiClient
    for lang in ('wikidata','fr','en.wikipedia.org.evil.example'):
        with pytest.raises(ValueError): WikiClient().get(lang,titles='Alpha')

def test_unlinked_exact_name_can_resolve_after_page_is_fetched():
    index=EntityIndex([page('Alex Nguyen',3,'','person')])
    assert index.resolved_mentions('en','Alex Nguyen')[0][0]=='wp:en:3'

def test_wikipedia_date_template_is_preserved():
    from vnbizgraph.entities import plain
    assert plain('{{Start date and age|df=yes|1993|8|8}}')=='1993-08-08'

def test_unlinked_company_homonym_requires_disambiguation():
    index=EntityIndex([page('Alpha Bank',1,''),page('Alpha Bank (Vietnam)',2,'')])
    assert not index.mark('en','Alpha Bank acquired Beta')[1]
    assert index.mark('en','[[Alpha Bank (Vietnam)|Alpha Bank]] acquired Beta')[1][0][2]=='wp:en:2'

def test_unlinked_relative_does_not_transfer_their_role():
    edges,ex=extract('[[Alex Nguyen]] là em trai ông Jack Doe (Chủ tịch [[Alpha]]).')
    assert all(e['source']!='wp:en:3' for e in edges)
    assert all(ex.index.entities[e['source']]['name']=='Jack Doe' for e in edges)

def test_person_title_must_not_assign_other_company_role():
    p=page('Alex Nguyen',3,'','person')
    p['wikitext']='{{Infobox person|known_for=Founder & CEO Other Coffee, Co-founder [[Alpha]]}}'
    index=EntityIndex([p,page('Alpha',1,'')]);ex=Extractor(index)
    from vnbizgraph.entities import infoboxes
    ex.structured(p,'wp:en:3',infoboxes(p)[0]); assert not ex.edges

def test_unrelated_foundation_year_is_not_acquisition_date():
    assert not extract('[[Alpha]] acquired [[Beta]], founded in 2000.')[0]

def test_appointment_role_of_another_person_is_not_attached():
    assert not extract('In 2020, [[Alpha]] appointed [[Alex Nguyen]] alongside Jack Doe as CEO.')[0]

@pytest.mark.parametrize('title',['Company','Subsidiary','Công ty','Công ty con','Công ty cổ phần'])
def test_generic_concept_is_not_a_company_instance(title):
    from vnbizgraph.entities import classify
    assert classify(page(title,8,'')) is None

def test_redirect_from_role_name_to_actor_is_not_identity(monkeypatch):
    import vnbizgraph.entities as entities
    from vnbizgraph.storage import save_json
    actor=page('Actor Example',5,"'''Actor Example''' is an actor who played Victor Example.",'person')
    save_json(entities.ROOT/'data/raw/en/aliases-fixture.json',[{'from':'Victor Example','to':'Actor Example'}])
    index=EntityIndex([actor]); assert index.resolve('en','Victor Example') is None

def test_declared_bold_alias_can_resolve_redirect():
    import vnbizgraph.entities as entities
    from vnbizgraph.storage import save_json
    company=page('Alpha Corporation',5,"'''Alpha Corporation''' ('''AlphaCorp''') is a company.")
    save_json(entities.ROOT/'data/raw/en/aliases-fixture.json',[{'from':'AlphaCorp','to':'Alpha Corporation'}])
    assert EntityIndex([company]).resolve('en','AlphaCorp')=='wp:en:5'

@pytest.mark.parametrize('title',['Doanh nhân','Businessperson','List of Vietnamese businesspeople'])
def test_generic_person_or_list_is_not_an_individual(title):
    from vnbizgraph.entities import classify
    assert classify(page(title,8,'','person')) is None

def test_scope_does_not_match_across_unrelated_categories():
    from vnbizgraph.entities import vietnam_scope
    p=page('Foreign Company',8,'');p['categories']=['Category:Companies of the United States','Category:Articles mentioning Vietnam']
    assert not vietnam_scope(p)

def test_deceased_homonym_cannot_take_undated_current_role():
    from vnbizgraph.entities import infoboxes
    company=page('Alpha',1,'');company['wikitext']='{{Infobox company|key_people=[[Alex Nguyen]] (CEO)}}'
    person=page('Alex Nguyen',3,'','person');person['wikitext']='{{Infobox person|death_date={{death date and age|1990|1|1|1900|1|1}}}}'
    ex=Extractor(EntityIndex([company,person]));ex.structured(company,'wp:en:1',infoboxes(company)[0])
    assert not ex.edges and ex.candidates[0]['reason']=='role_after_death_or_undated_deceased_person'
