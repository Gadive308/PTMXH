"""Synthetic coverage fixtures, never exported as Wikipedia research data."""
from test_pipeline import page, isolate_test_metadata
from vnbizgraph.entities import EntityIndex
from vnbizgraph.extract import Extractor
from vnbizgraph.tables import table_rows

def run(body,pages=None):
    pages=pages or [page('Alpha',1,body)]
    ex=Extractor(EntityIndex(pages));ex.prose(pages[0],'wp:en:1')
    return ex

def test_listing_table_requires_an_identified_exchange_and_consistent_issuer():
    exchange=page('Sở Giao dịch Alpha',2,"Sở Giao dịch Alpha (AXX) là sàn giao dịch. AXX là công ty con của Alpha Group.",'exchange','vi')
    exchange['categories']=['Thể loại:Công ty Việt Nam']
    listing=page('Danh sách công ty Việt Nam',1,'Niêm yết tại [[Sở Giao dịch Alpha]].\n{|\n!Mã!!Tên công ty!!Sàn\n|-\n|AAA||Công ty Cổ phần Gỗ và Giấy Bắc Nam||AXX\n|-\n|BBB||Công ty Beta||UPCoM\n|-\n|CCC||Công ty Gamma||AXX\n|-\n|CCC||Công ty Delta||AXX\n|}',lang='vi')
    ex=Extractor(EntityIndex([listing,exchange]));ex.run([listing],persist=False)
    edges=list(ex.edges.values())
    assert len(edges)==1 and edges[0]['type']=='LISTED_ON'
    assert ex.evidence[edges[0]['evidence_ids'][0]]['attributes']['ticker']=='AAA'

def test_historical_role_cell_uses_named_employer_only():
    body='== Năm 2018 ==\n{|\n!Họ và tên!!Chức danh!!Nguồn tài sản\n|-\n|Nguyễn Minh An||Chủ tịch HĐQT Công ty Beta||Công ty Gamma\n|}'
    listing=page('Danh sách doanh nhân Việt Nam',1,body,lang='vi')
    company=page('Công ty Beta',2,'',lang='vi')
    ex=Extractor(EntityIndex([listing,company]));ex.run([listing],persist=False)
    edge,=ex.edges.values()
    assert (edge['target'],edge['type'])==('wp:vi:2','CHAIRPERSON_OF')
    assert ex.evidence[edge['evidence_ids'][0]]['attributes']['as_reported_in_year']=='2018'

def test_event_article_can_supply_but_not_become_corporate_endpoint():
    reference=page('Annual meeting',1,'')
    reference.update(wikitext='[[Jane Smith]] is CEO of [[Beta]]. The founder attended.',categories=[])
    firm=page('Beta',2,'');person=page('Jane Smith',3,'','person')
    ex=Extractor(EntityIndex([reference,firm,person]))
    reference['wikitext']='[[Jane Smith]] is chief executive officer of [[Beta]].'
    ex.run([reference],persist=False)
    edge,=ex.edges.values()
    assert (edge['source'],edge['type'],edge['target'])==('wp:en:3','CEO_OF','wp:en:2')

def test_old_and_new_corporate_disclosures_share_an_edge_but_keep_observation_time():
    bank=page('Alpha Bank',1,'')
    bank['wikitext']='{{Infobox company|key_people=Jane Smith (CEO)}}'
    older=dict(bank,revision_id=77,revision_timestamp='2014-10-03T00:00:00Z',historical_observation=True,
               revision_url='https://en.wikipedia.org/w/index.php?oldid=77')
    ex=Extractor(EntityIndex([bank]));stats=ex.run([bank,older],persist=False)
    assert stats['pages']==1 and stats['source_revisions']==2
    edge,=ex.edges.values()
    assert {ex.evidence[k]['revision_id'] for k in edge['evidence_ids']}=={77,100}
    archived=next(ex.evidence[k] for k in edge['evidence_ids'] if ex.evidence[k]['revision_id']==77)
    assert archived['attributes']['as_of_revision_timestamp']==older['revision_timestamp']
    assert archived['attributes']['temporal_status']=='reported_in_archived_revision'
    assert edge['event_year'] is None

def test_table_rowspan_keeps_role_column_alignment():
    table='{|\n|+\n!Company!!Chairman!!CEO\n|-\n|Beta||rowspan="2"|Alex Nguyen||John Smith\n|-\n|Gamma||Alice Smith\n|}'
    rows=table_rows(table)
    assert [c.raw.strip() for c in rows[2]]==['Gamma','Alex Nguyen','Alice Smith']
    ex=run('== Subsidiaries ==\n'+table)
    edges=list(ex.edges.values())
    assert sum(e['type']=='CHAIRPERSON_OF' for e in edges)==2
    assert sum(e['type']=='CEO_OF' for e in edges)==2
    assert sum(e['type']=='SUBSIDIARY_OF' for e in edges)==2

def test_company_type_and_group_equity_are_specific_to_each_row():
    ex=run("== Group companies ==\n{|\n!Company!!Type!!Group's equity<br />shareholding\n"
           "|-\n|Beta Limited||Subsidiary||100%\n|-\n|Gamma Limited||Associate||20%\n|}")
    assert sorted(e['type'] for e in ex.edges.values())==['OWNS','OWNS','SUBSIDIARY_OF']

def test_subsidiary_name_column_belongs_to_its_row_parent():
    ex=run('== Cơ cấu ==\n{|\n!Tên công ty!!Tên công ty con\n|-\n|Alpha||Gamma Limited\n|}')
    edge,=ex.edges.values()
    assert ex.index.entities[edge['target']]['name']=='Alpha'
    assert ex.index.entities[edge['source']]['name']=='Gamma Limited'

def test_nested_subsidiary_list_attaches_to_row_parent():
    ex=run('== Subsidiaries ==\n{|\n!Company!!Subsidiaries\n|-\n|Beta||\n#Gamma Limited\n#Delta Limited\n|}')
    triples={(ex.index.entities[e['source']]['name'],e['type'],ex.index.entities[e['target']]['name']) for e in ex.edges.values()}
    assert ('Gamma Limited','SUBSIDIARY_OF','Beta') in triples
    assert ('Gamma Limited','SUBSIDIARY_OF','Alpha') not in triples

def test_unknown_person_from_explicit_leadership_list():
    ex=run('== Board of directors ==\n* Jane Smith: CEO\n* John Smith: Deputy CEO\n')
    assert len(ex.edges)==2
    assert {e['type'] for e in ex.edges.values()}=={'CEO_OF','DEPUTY_CEO_OF'}
    assert next(ex.index.entities[e['source']]['name'] for e in ex.edges.values() if e['type']=='CEO_OF')=='Jane Smith'

def test_unknown_role_not_transferred_from_other_company():
    ex=run('== Leadership ==\n* Jane Smith: CEO Other Company\n')
    assert not ex.edges

def test_indirect_ownership_table_is_not_direct_edge():
    ex=run('== Subsidiaries ==\n{|\n!Company!!Ownership\n|-\n|colspan="2"|Indirect subsidiaries\n|-\n|Beta Limited||100%\n|}')
    assert not ex.edges

def test_historical_list_term_has_past_status():
    ex=run('== Leadership ==\n=== CEO ===\n* 2000 - 2010: Jane Smith\n')
    edge=next(iter(ex.edges.values()))
    assert ex.evidence[edge['evidence_ids'][0]]['attributes']['temporal_status']=='historical'

def test_person_article_pronoun_founding_has_source_evidence():
    p=page('Jane Smith',1,'She founded Công ty TNHH Beta.','person')
    ex=run('',[p]);edge=next(iter(ex.edges.values()))
    assert edge['source']=='wp:en:1' and edge['type']=='FOUNDED'
    ev=ex.evidence[edge['evidence_ids'][0]]
    assert ev['attributes']['coreference']=='previous_unique_typed_antecedent'
    assert ev['attributes']['antecedent_text']=='Article title: Jane Smith'

def test_person_role_from_local_heading():
    ex=run('== Ban điều hành ==\nÔng Nguyễn Minh An giữ chức Tổng Giám đốc, thay người tiền nhiệm.')
    assert len(ex.edges)==1
    assert ex.index.entities[next(iter(ex.edges.values()))['source']]['name']=='Nguyễn Minh An'

def test_does_not_assume_article_company_for_arbitrary_named_role():
    ex=run('== Other events ==\nÔng Nguyễn Minh An giữ chức Tổng Giám đốc, thay người tiền nhiệm.')
    assert not ex.edges

def test_future_foundation_not_accepted_with_pronoun():
    p=page('Jane Smith',1,'She plans to establish Công ty TNHH Beta.','person')
    assert not run('',[p]).edges

def test_unknown_person_appositive_does_not_become_article_person():
    pages=[page('Jane Smith',1,'Jane Smith là em gái ông Nguyễn Minh An (Chủ tịch [[Beta]]).','person'),page('Beta',2,'')]
    ex=run('',pages)
    assert all(e['source']!='wp:en:1' for e in ex.edges.values())
    assert any(ex.index.entities[e['source']]['name']=='Nguyễn Minh An' for e in ex.edges.values())

def test_self_closing_reference_does_not_erase_prose_or_heading():
    from vnbizgraph.entities import strip_refs
    raw='Alpha<ref name="x"/> owns Beta.\n== Awards ==\nAn award<ref>citation</ref>'
    assert strip_refs(raw)=='Alpha owns Beta.\n== Awards ==\nAn award'
    ex=run('== Subsidiaries ==\n* Beta Limited<ref name="x"/>\n== Awards ==\n* Best Bank<ref>citation</ref>')
    assert len(ex.edges)==1
    assert ex.index.entities[next(iter(ex.edges.values()))['source']]['name']=='Beta Limited'

def test_minority_subsection_does_not_mean_subsidiary():
    ex=run('== Công ty con ==\n=== Các công ty sở hữu dưới 50% vốn điều lệ ===\n* Công ty TNHH Beta\n')
    assert not ex.edges

def test_mixed_facilities_and_subsidiaries_need_explicit_subheading():
    ex=run('== Factories and subsidiaries ==\n* Central Dairy Factory: District 7\n'
           '=== Major brands ===\n* Drinking yogurt: Fresh Day\n'
           '=== Subsidiaries ===\n* Beta Limited\n** Delta Limited\n')
    assert [ex.index.entities[e['source']]['name'] for e in ex.edges.values()]==['Beta Limited']

def test_reciprocal_codeshare_lists_count_once():
    def body(carrier,partner):
        return f'== Codeshare agreements ==\n{carrier} codeshares with the following airlines:\n* [[{partner}]]\n== Fleet ==\n* [[Unrelated]]'
    pages=[page('Alpha',1,body('Alpha','Beta')),page('Beta',2,body('Beta','Alpha'))]
    ex=Extractor(EntityIndex(pages));ex.run(pages,persist=False)
    edge,=ex.edges.values()
    assert edge['type']=='CODESHARES_WITH' and len(edge['evidence_ids'])==2

def test_subsidiary_address_changes_do_not_create_distinct_companies():
    ex=run('== Subsidiaries ==\n* Beta Dairy Co., Ltd., District 7\n* Beta Dairy Co., Ltd., District 9\n* Delta Inc. Joint venture with Gamma\n')
    edge,=ex.edges.values()
    assert ex.index.entities[edge['source']]['name']=='Beta Dairy Co., Ltd'
    assert len(edge['evidence_ids'])==2

def test_school_is_not_company_from_subsidiaries_field():
    from vnbizgraph.mentions import valid_name
    assert not valid_name('FPT University','Organization',typed_slot=True)

def test_counts_and_unbalanced_wikilinks_do_not_name_a_corporation():
    from vnbizgraph.mentions import valid_name
    assert not valid_name('19 công ty TNHH MTV','Organization',typed_slot=True)
    assert not valid_name('Beta Limited]]','Organization',typed_slot=True)

def test_vietnamese_summary_infobox_is_corporate_template():
    from vnbizgraph.entities import classify,infoboxes
    p=page('Công ty An Bình',1,'',lang='vi');p['wikitext']='{{Tóm tắt về công ty|thành viên chủ chốt=Chủ tịch HĐQT:<br>Nguyễn Minh An<br>Tổng giám đốc: Trần Minh Bình}}'
    assert classify(p)=='Organization'
    ex=Extractor(EntityIndex([p]));ex.structured(p,'wp:vi:1',infoboxes(p)[0])
    assert {e['type'] for e in ex.edges.values()}=={'CEO_OF','CHAIRPERSON_OF'}

def test_industry_adjectives_do_not_hide_company_type():
    from vnbizgraph.entities import classify
    p=page('Beta',2,'');p['wikitext']="'''Beta''' is a multinational educational technology company."
    assert classify(p)=='Organization'

def test_named_appointment_object_has_role_and_date():
    ex=run('In 2020, Alpha appointed Jane Smith as CEO.')
    assert any(e['type']=='APPOINTED' and e['source']=='wp:en:1' for e in ex.edges.values())
    assert all(e['event_year']=='2020' for e in ex.edges.values() if e['type']=='APPOINTED')

def test_passive_appointment_does_not_invent_appointing_company():
    ex=run('In 2020, Jane Smith was appointed CEO of Alpha.')
    assert not any(e['type']=='APPOINTED' for e in ex.edges.values())
    assert any(e['type']=='CEO_OF' for e in ex.edges.values())

def test_explicit_appointment_not_counted_again_as_same_predicate_role():
    from vnbizgraph.identity import reconcile
    ex=run('',[page('Alpha',1,'In 2020, Alpha appointed Jane Smith as CEO of Beta.'),page('Beta',2,'')])
    reconcile(ex)
    assert {e['type'] for e in ex.edges.values()}=={'APPOINTED'}

def test_independent_role_observation_survives_appointment_deduplication():
    from vnbizgraph.identity import reconcile
    ex=run('',[page('Alpha',1,'In 2020, Alpha appointed Jane Smith as CEO of Beta.\nJane Smith is CEO of Beta.'),page('Beta',2,'')])
    reconcile(ex)
    assert {e['type'] for e in ex.edges.values()}=={'APPOINTED','CEO_OF'}
    edge=next(e for e in ex.edges.values() if e['type']=='CEO_OF')
    assert all('appointed' not in ex.evidence[i]['text'] for i in edge['evidence_ids'])

def test_coordinated_roles_keep_person_but_change_company():
    ex=run('',[page('Alpha',1,'Jane Smith is chairman of Alpha and CEO of Beta.'),page('Beta',2,'')])
    triples={(ex.index.entities[e['source']]['name'],e['type'],ex.index.entities[e['target']]['name']) for e in ex.edges.values()}
    assert ('Jane Smith','CHAIRPERSON_OF','Alpha') in triples
    assert ('Jane Smith','CEO_OF','Beta') in triples
    assert ('Jane Smith','CEO_OF','Alpha') not in triples

def test_coordinated_role_does_not_transfer_across_new_person():
    ex=run('',[page('Alpha',1,'Jane Smith is chairman of Alpha and John Smith is CEO of Beta.'),page('Beta',2,'')])
    ceo=next(e for e in ex.edges.values() if e['type']=='CEO_OF')
    assert ex.index.entities[ceo['source']]['name']=='John Smith'

def test_dated_biography_career_list_has_implicit_person():
    p=page('Jane Smith',1,'== Career ==\n* 2001–2005: CEO of Alpha\n','person')
    ex=run('',[p,page('Alpha',2,'')])
    edge=next(iter(ex.edges.values()))
    assert edge['source']=='wp:en:1' and edge['type']=='CEO_OF'
    assert ex.evidence[edge['evidence_ids'][0]]['attributes']['temporal_status']=='historical'

def test_family_list_does_not_inherit_biography_person():
    p=page('Jane Smith',1,'== Family ==\n* 2001–2005: CEO of Alpha\n','person')
    assert not run('',[p,page('Alpha',2,'')]).edges

def test_unlinked_department_or_institution_is_not_company():
    for name in ('Cục Hàng không Việt Nam','Tổng cục Thuế','Sân bay Nội Bài','Bệnh viện Trung ương','UBND tỉnh Hậu Giang','Hiệp hội Thép Việt Nam'):
        ex=run('Ông Nguyễn Minh An là Giám đốc '+name+'.')
        assert not ex.edges

def test_group_membership_does_not_imply_subsidiary_control():
    ex=run('== Tập đoàn thành viên ==\n{|\n!Company!!CEO\n|-\n|Beta Limited||Jane Smith\n|}')
    assert not any(e['type']=='SUBSIDIARY_OF' for e in ex.edges.values())
    assert any(e['type']=='CEO_OF' for e in ex.edges.values())

def test_board_membership_vietnamese_synonym():
    from vnbizgraph.extract import roles
    assert roles('Ủy viên HĐQT')==['BOARD_MEMBER_OF']

def test_former_name_field_is_identity_but_predecessor_is_not():
    p=page('Alpha',1,'');p['wikitext']='{{Infobox company|former_names={{ubl|Beta Limited (1990–2000)|Gamma Limited (2000–2010)}}|predecessor=Delta Limited}}'
    index=EntityIndex([p])
    assert index.resolve('en','Beta Limited')=='wp:en:1'
    assert index.resolve('en','Gamma Limited')=='wp:en:1'
    assert index.resolve('en','Delta Limited') is None
    assert len(index.entities['wp:en:1']['alias_evidence'])==2

def test_explicit_vietnamese_person_scope_without_business_category():
    p=page('Jane Smith',1,'Jane Smith is a Vietnamese entrepreneur.','person');p['categories']=[]
    assert EntityIndex([p]).entities['wp:en:1']['in_vietnam_scope']

def test_foreign_company_mentioning_vietnamese_partner_keeps_foreign_scope():
    p=page('Alpha',1,'Alpha is a company based in France. Its partner is the Vietnamese company Beta.');p['categories']=[]
    assert not EntityIndex([p]).entities['wp:en:1']['in_vietnam_scope']

def test_noncorporate_geographic_and_military_roles_rejected():
    from vnbizgraph.mentions import valid_name
    for name in ('nước Việt Nam','Tỉnh ủy Hà Nam','Binh đoàn 16','Kho bạc Nhà nước Việt Nam'):
        assert not valid_name(name,'Organization',typed_slot=True)

def test_explicit_role_applies_to_each_company_in_colon_list():
    ex=run('',[page('Jane Smith',1,'Jane Smith is chairman of: Alpha; Beta.','person'),page('Alpha',2,''),page('Beta',3,'')])
    assert {(e['type'],ex.index.entities[e['target']]['name']) for e in ex.edges.values()}=={('CHAIRPERSON_OF','Alpha'),('CHAIRPERSON_OF','Beta')}

def test_role_list_does_not_create_government_or_clause_targets():
    p=page('Nguyễn Minh An',1,'Ông là Chủ tịch HĐQT của: Công ty TNHH Beta; UBND tỉnh Hà Nam; Công ty Gamma là một đối tác.','person')
    ex=run('',[p])
    assert len(ex.edges)==1
    assert ex.index.entities[next(iter(ex.edges.values()))['target']]['name']=='Công ty TNHH Beta'

def test_role_preposition_colon_is_not_entity_name():
    p=page('Nguyễn Minh An',1,'Ông là Chủ tịch HĐQT của: Ngân hàng Beta.','person')
    ex=run('',[p])
    assert ex.index.entities[next(iter(ex.edges.values()))['target']]['name']=='Ngân hàng Beta'

def test_unlinked_birth_name_does_not_become_stage_name_bank_officer():
    from vnbizgraph.entities import infoboxes
    bank=page('Alpha Bank',1,'');bank['wikitext']='{{Infobox company|key_people=Nguyễn Minh An (CEO)}}'
    artist=page('Stage Artist',2,'','person');artist['wikitext']="{{Infobox person|name=Nguyễn Minh An}}\n'''Stage Artist''' is a musician."
    ex=Extractor(EntityIndex([bank,artist]));ex.structured(bank,'wp:en:1',infoboxes(bank)[0])
    edge=next(iter(ex.edges.values()))
    assert edge['source']!='wp:en:2'
    assert ex.index.entities[edge['source']]['name']=='Nguyễn Minh An'
    assert all(eid!='wp:en:2' for _,__,eid in ex.index.mark('en','Nguyễn Minh An is CEO of Alpha Bank.')[1])

def test_explicit_link_to_person_alias_retains_article_identity():
    from vnbizgraph.mentions import resolve_mention
    artist=page('Stage Artist',2,'','person');artist['wikitext']='{{Infobox person|name=Nguyễn Minh An}}'
    bank=page('Alpha Bank',1,'');index=EntityIndex([bank,artist])
    assert resolve_mention(index,bank,'[[Stage Artist|Nguyễn Minh An]]','Person','wp:en:1','test',typed_slot=True)=='wp:en:2'

def test_bank_link_to_secondary_name_does_not_merge_officer_with_artist():
    bank=page('Alpha Bank',1,'');bank['wikitext']='{{Infobox company|key_people=[[Nguyễn Minh An]] - CEO}}'
    artist=page('Stage Artist',2,'','person');artist['wikitext']='{{Infobox person|name=Nguyễn Minh An}}'
    index=EntityIndex([bank,artist])
    assert index.linked_entities('en','[[Nguyễn Minh An]]')[0][0] is None
    ex=Extractor(index);ex.run([bank],persist=False)
    officers=[index.entities[e['source']] for e in ex.edges.values() if e['type']=='CEO_OF']
    assert len(officers)==1
    assert officers[0]['name']=='Nguyễn Minh An' and not officers[0]['pages']

def test_names_under_explicit_previous_role_heading_are_historical():
    ex=run('== Previous CEO ==\n* Jane Smith (2000–2005)\n* John Smith (2006)\n')
    assert len(ex.edges)==2
    assert all(ex.evidence[i]['attributes']['temporal_status']=='historical' for e in ex.edges.values() for i in e['evidence_ids'])

def test_names_under_generic_leadership_heading_do_not_invent_role():
    assert not run('== Leadership ==\n* Jane Smith\n').edges

def test_appointment_resolution_does_not_take_predecessor_company():
    ex=run('',[page('Alpha',1,'Tháng 2 năm 2011, Alpha có nghị quyết bổ nhiệm Nguyễn Minh An làm Tổng giám đốc thay thế cho Jane Smith của Beta.'),page('Beta',2,'')])
    edge=next(e for e in ex.edges.values() if e['type']=='APPOINTED')
    ev=ex.evidence[edge['evidence_ids'][0]]
    assert edge['event_year']=='2011'
    assert ex.index.entities[edge['target']]['name']=='Nguyễn Minh An'
    assert 'role_company_id' not in ev['attributes']

def test_vietnamese_date_template_keeps_founding_date():
    from vnbizgraph.entities import plain
    assert plain('{{Ngày bắt đầu và tuổi|1990|2|3}}')=='1990-02-03'

def test_bulleted_template_preserves_visible_names_and_separate_slots():
    from vnbizgraph.entities import plain
    from vnbizgraph.mentions import split_names
    raw='{{bulleted list|\n | Jane Smith (CEO)\n | John Smith (Chairman)\n}}'
    assert 'Jane Smith' in plain(raw) and 'John Smith' in plain(raw)
    assert split_names(raw)==['Jane Smith (CEO)','John Smith (Chairman)']

def test_own_board_is_contextual_appointing_actor():
    ex=run('In 2020, the board appointed Jane Smith as CEO.')
    assert any(e['type']=='APPOINTED' for e in ex.edges.values())

def test_vietnamese_share_purchase_does_not_need_cua():
    ex=run('',[page('Alpha',1,'Năm 2020, Alpha mua lại 95% cổ phần Beta.'),page('Beta',2,'')])
    assert {e['type'] for e in ex.edges.values()}=={'ACQUIRED_STAKE_IN'}

def test_short_corporate_acronym_resolves_only_when_explicit_alias():
    p=page('Alpha',1,'');p['wikitext']="{{Infobox company|name=FPT}}\n'''Alpha''' ('''FPT''') is a company."
    index=EntityIndex([p]);assert index.mark('en','FPT acquired Beta.')[1][0][2]=='wp:en:1'

def test_event_does_not_take_target_foundation_date():
    from vnbizgraph.events import anchored_year
    text='Alpha acquired Beta, founded in 1990.'
    assert anchored_year(text,0,19)==(None,None)

def test_associate_group_is_not_subsidiary_due_to_parent_heading():
    ex=run('== Subsidiaries and associates ==\n{|\n!Company!!Ownership\n|-\n|colspan="2"|Associates\n|-\n|Beta Limited||9%\n|}')
    assert {e['type'] for e in ex.edges.values()}=={'OWNS'}

def test_identity_merge_needs_shared_company_for_unknown_people():
    from vnbizgraph.mentions import resolve_mention
    from vnbizgraph.identity import reconcile
    a=page('Alpha',1,'');b=page('Beta',2,'');ex=Extractor(EntityIndex([a,b]))
    p=resolve_mention(ex.index,a,'Jane Smith','Person','wp:en:1','test',typed_slot=True)
    q=resolve_mention(ex.index,b,'Jane Smith','Person','wp:en:2','test',typed_slot=True)
    ex.propose(a,p,'CEO_OF','wp:en:1','Jane Smith is CEO of Alpha.','test','1')
    ex.propose(b,q,'CEO_OF','wp:en:1','Jane Smith is CEO of Alpha.','test','2')
    audit=reconcile(ex)
    assert len(ex.edges)==1 and len(audit['merges'])==1

def test_unknown_same_names_without_common_employer_are_quarantined():
    from vnbizgraph.mentions import resolve_mention
    from vnbizgraph.identity import reconcile
    a=page('Alpha',1,'');b=page('Beta',2,'');ex=Extractor(EntityIndex([a,b]))
    p=resolve_mention(ex.index,a,'Jane Smith','Person','wp:en:1','test',typed_slot=True)
    q=resolve_mention(ex.index,b,'Jane Smith','Person','wp:en:2','test',typed_slot=True)
    ex.propose(a,p,'CEO_OF','wp:en:1','Jane Smith is CEO of Alpha.','test','1')
    ex.propose(b,q,'CEO_OF','wp:en:2','Jane Smith is CEO of Beta.','test','2')
    audit=reconcile(ex)
    assert not ex.edges and audit['quarantined_edges']==2

def test_list_page_is_evidence_not_a_counted_node():
    p=page('List of banks in Vietnam',1,'')
    p['wikitext']='{|\n!Bank!!CEO\n|-\n|Beta Limited||Jane Smith\n|}'
    ex=Extractor(EntityIndex([p]));stats=ex.run([p],persist=False)
    assert stats['accepted_nodes']==2 and stats['accepted_edges']==1
    assert all(not e[k].startswith('context:') for e in ex.edges.values() for k in ('source','target'))

def test_foreign_sources_cannot_expand_foreign_subsidiary_graph():
    a=page('Alpha',1,'')
    f=page('Foreign Company',2,'Foreign Company owns [[Alpha]].\n== Subsidiaries ==\n* Other Limited')
    f['categories']=['Category:Companies of France']
    ex=Extractor(EntityIndex([a,f]));stats=ex.run([a,f],persist=False)
    assert stats['accepted_edges']==1
    assert {e['type'] for e in ex.edges.values()}=={'OWNS'}

def test_short_alias_cannot_match_longer_unknown_company_name():
    p=page('Vincom',1,'');q=page('Ngân hàng Sài Gòn',2,'')
    index=EntityIndex([p,q])
    assert not index.mark('vi','Ngân hàng Sài Gòn-Hà Nội')[1]
    assert not index.mark('en','Vincom Retail')[1]

def test_evidence_attributes_do_not_overwrite_other_person_role():
    pages=[page('Alpha',1,'Jane Smith is chairman of Alpha and John Smith is CEO of Alpha.')]
    ex=run('',pages)
    for edge in ex.edges.values():
        ev=ex.evidence[edge['evidence_ids'][0]]
        assert ev['attributes']['role_text'].casefold()==('chairman' if edge['type']=='CHAIRPERSON_OF' else 'ceo')

def test_former_owner_does_not_make_present_chairman_historical():
    p=page('Jane Smith',1,'She is chairman of Alpha and former owner of Beta.','person')
    ex=run('',[p,page('Alpha',2,''),page('Beta',3,'')])
    chair=next(e for e in ex.edges.values() if e['type']=='CHAIRPERSON_OF')
    assert ex.evidence[chair['evidence_ids'][0]]['attributes']['temporal_status']!='historical'

def test_founding_council_chair_is_not_board_chair():
    ex=run('Ông Nguyễn Minh An là Chủ tịch Hội đồng Sáng lập Alpha.')
    assert not ex.edges

def test_legal_form_difference_is_not_identity_evidence():
    from vnbizgraph.identity import corporate_key
    assert corporate_key('Công ty cổ phần Phụ tùng Ô tô')!=corporate_key('Công ty TNHH Phụ tùng Ô tô')

def test_named_company_stops_at_temporal_clause():
    p=page('Nguyễn Minh An',1,'Ông Nguyễn Minh An từng giữ chức Tổng giám đốc Ngân hàng Beta từ cuối năm 2008 đến đầu năm 2011.','person')
    ex=run('',[p])
    assert any(ex.index.entities[e['target']]['name']=='Ngân hàng Beta' for e in ex.edges.values())
    assert not any('từ cuối' in ex.index.entities[e['target']]['name'] for e in ex.edges.values())

def test_deputy_and_specialist_roles_do_not_gain_senior_or_generic_role():
    from vnbizgraph.extract import roles
    assert roles('Phó Tổng giám đốc')==['DEPUTY_CEO_OF']
    assert roles('Phó Chủ tịch HĐQT')==['VICE_CHAIRPERSON_OF']
    assert roles('Giám đốc tài chính')==['CFO_OF']
    assert roles('Giám đốc vận hành')==['COO_OF']
    assert roles('Giám đốc')==['DIRECTOR_OF']
    assert roles('Tổng giám đốc')==['CEO_OF']

def test_board_membership_requires_explicit_member_phrase():
    from vnbizgraph.extract import roles
    assert 'BOARD_MEMBER_OF' not in roles('Phó Chủ tịch HĐQT')
    assert set(roles('Phó Chủ tịch HĐQT kiêm thành viên HĐQT'))=={'VICE_CHAIRPERSON_OF','BOARD_MEMBER_OF'}

def test_deputy_ceo_edge_has_distinct_type():
    ex=run('',[page('Alpha',1,'[[Alex Nguyen]] is deputy CEO of [[Alpha]].'),page('Alex Nguyen',2,'','person')])
    assert {e['type'] for e in ex.edges.values()}=={'DEPUTY_CEO_OF'}

def test_partial_markup_is_not_part_of_entity_name():
    from vnbizgraph.mentions import clean_name
    assert clean_name('| Công ty TNHH Beta')=='Công ty TNHH Beta'
    assert clean_name("Nguyễn Minh An'''")=='Nguyễn Minh An'

def test_unaccented_name_requires_shared_corporate_endpoint():
    from vnbizgraph.mentions import resolve_mention
    from vnbizgraph.identity import reconcile
    a=page('Alpha',1,'');b=page('Beta',2,'');ex=Extractor(EntityIndex([a,b]))
    p=resolve_mention(ex.index,a,'Dang Ngoc Hoa','Person','wp:en:1','test',typed_slot=True)
    q=resolve_mention(ex.index,b,'Đặng Ngọc Hòa','Person','wp:en:2','test',typed_slot=True)
    ex.propose(a,p,'CEO_OF','wp:en:1','Dang Ngoc Hoa is CEO of Alpha.','test','1')
    ex.propose(b,q,'CEO_OF','wp:en:1','Đặng Ngọc Hòa is CEO of Alpha.','test','2')
    audit=reconcile(ex)
    assert len(ex.edges)==1 and len(audit['merges'])==1

def test_two_accented_name_variants_are_not_merged_by_accent_folding():
    from vnbizgraph.mentions import resolve_mention
    from vnbizgraph.identity import reconcile
    a=page('Alpha',1,'');ex=Extractor(EntityIndex([a]))
    for name in ('Nguyễn Quang Bảo','Nguyễn Quảng Bảo'):
        p=resolve_mention(ex.index,a,name,'Person','wp:en:1','test',typed_slot=True)
        ex.propose(a,p,'CEO_OF','wp:en:1',name+' là CEO Alpha.','test',name)
    assert not reconcile(ex)['merges']
    assert len(ex.edges)==2
