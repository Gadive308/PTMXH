import json
import xml.etree.ElementTree as ET
from pathlib import Path
from vnbizgraph.schema import RELATIONS
from vnbizgraph.storage import ROOT, read_json, read_jsonl

def main():
    m=read_json(ROOT/'results/metrics.json'); db=read_json(ROOT/'results/neo4j_verification.json',{})
    a=read_json(ROOT/'results/network_analysis.json',{}); sample=read_json(ROOT/'data/evaluation/sample_manifest.json',{})
    audit=read_json(ROOT/'results/data_audit.json',{})
    edges=read_jsonl(ROOT/'data/processed/edges.jsonl')
    accepted_evidence={eid for edge in edges for eid in edge['evidence_ids']}
    source_pages={(r['language'],r['page_id']) for r in read_jsonl(ROOT/'data/processed/evidence.jsonl') if r['id'] in accepted_evidence}
    replay=read_json(ROOT/'results/replay_verification.json',{})
    expected=(m['accepted_nodes'],m['accepted_edges'])
    if expected!=(db.get('second_import',{}).get('nodes'),db.get('second_import',{}).get('edges')) or expected!=(a.get('nodes'),a.get('edges')):
        raise RuntimeError('Metrics, Neo4j and network analysis refer to different datasets; refresh downstream results first')
    if not audit.get('passed') or expected!=(audit.get('nodes'),audit.get('edges')):
        raise RuntimeError('A passing audit for this dataset is required before building the status report')
    if a.get('snapshot')!=db.get('snapshot'):
        raise RuntimeError('Analysis and Neo4j snapshot fingerprints differ')
    pilot=read_json(ROOT/'results/pilot_resolved_metrics.json',read_json(ROOT/'results/pilot_metrics.json',{}))
    survey=read_json(ROOT/'results/survey_summary.json',{})
    additional=read_json(ROOT/'data/manifests/development-additions.json',{})
    tests=ET.parse(ROOT/'results/tests.xml').getroot().find('testsuite') if (ROOT/'results/tests.xml').exists() else None
    discoveries={lang:read_json(ROOT/f'data/manifests/discovery-{lang}.json',{}) for lang in ('en','vi')}
    lines=['# Trạng thái thực nghiệm','',f'Sinh từ dữ liệu lúc `{m["generated_at"]}`. Tất cả cạnh mang trạng thái chấp nhận theo luật, chưa được kiểm chứng độc lập.','',
           '| Chỉ tiêu | Thực tế | Trạng thái |','|---|---:|---|',
           f'| Ít nhất 2.000 nút lõi duy nhất | {m["accepted_nodes"]} | {"Đã đạt theo chuẩn hóa hiện tại" if m["accepted_nodes"]>=2000 else "Chưa đạt"} |',
           f'| Ít nhất 5.000 cạnh sau gộp | {m["accepted_edges"]} | {"Đã đạt theo luật" if m["accepted_edges"]>=5000 else "Chưa đạt"} |',
           f'| Ít nhất 10 loại có dữ liệu thực tế | {m["relation_types"]} | {"Đã đạt về số loại" if m["relation_types"]>=10 else "Chưa đạt"} |',
           '| Precision >90% | Không có nhãn độc lập | Chưa được kiểm chứng |',
           f'| Mẫu đánh giá 400–500 cạnh | {sample.get("overall_sample",0)} cạnh | {"Đã chuẩn bị" if 400<=sample.get("overall_sample",0)<=500 else "Chưa đủ quần thể giữ lại để lấy mẫu yêu cầu"} |',
           f'| Neo4j và nhập lặp | {m["accepted_nodes"]} nút, {m["accepted_edges"]} cạnh, {m["relation_types"]} loại | {"Hai lần nhập khớp dữ liệu xuất" if db.get("idempotent") else "Chưa chạy xong"} |','',
           '## Phạm vi đã chạy','',f'- {m["pages"]} trang đã tải: {m["pages_by_language"]}.',
           f'- {m["typed_entities_before_edge_filter"]} thực thể định kiểu trước khi lọc cạnh; {m["cross_language_merges"]} phép hợp nhất qua liên kết ngôn ngữ.',
           f'- Nút được tính: {m["nodes_by_type"]}; chỉ nút gắn cạnh được chấp nhận.',
           f'- {m["candidate_observations"]} đề xuất quan sát; {m["review_observations"]} quan sát chờ kiểm tra; {m["evidence_records"]} bản ghi bằng chứng.',
           f'- {m["edges_with_text_evidence"]} cạnh có bằng chứng văn xuôi, {m.get("edges_with_table_evidence",0)} bằng chứng bảng, {m.get("edges_with_list_evidence",0)} bằng chứng danh sách; các nhóm có thể giao nhau.',
           f'- {m.get("nodes_without_own_article",0)} nút được nêu tên trong nguồn mà không cần bài riêng; {m.get("mention_identity_merges",0)} hợp nhất định danh bổ sung, {m.get("identity_quarantined_edges",0)} cạnh cách ly do tên chưa rõ.',
           f'- Tập phát triển {m["development_edges"]} cạnh, phần đánh giá {m["evaluation_edges"]} cạnh.','',
           '## Khảo sát và mở rộng','',f'Tái chạy {pilot.get("pages")} trang nguồn khảo sát cố định bằng bộ luật và từ điển đích cuối cùng thu được {pilot.get("accepted_nodes")} nút và {pilot.get("accepted_edges")} cạnh ({pilot.get("relation_types")} loại). Các bài bổ trợ dùng để định danh không được giả thành nguồn quan hệ trong thống kê này. Thống kê lúc khảo sát ban đầu, trước mở rộng và sửa luật, nằm trong pilot_metrics.json; hai mốc không phải so sánh có kiểm soát chỉ thay kích thước mẫu.','']
    lines.append(f'- Trong {m["pages"]} trang đầu vào, {len(source_pages)} trang trực tiếp cung cấp bằng chứng cho ít nhất một cạnh được giữ sau chuẩn hóa. Các trang còn lại vẫn có thể hỗ trợ khám phá và định danh.')
    lines.append(f'- Audit kiểm tra hàm băm của {audit.get("raw_hashes_verified",0)} phiên bản. Hai lần nhập Neo4j cho cùng số lượng, loại và đầu mút đã đối chiếu với dữ liệu xuất.' if db.get('exact_readback_verified') else f'- Audit kiểm tra hàm băm của {audit.get("raw_hashes_verified",0)} phiên bản.')
    if replay.get('passed') and replay.get('after',{}).get('metrics')=={k:v for k,v in m.items() if k!='generated_at'}:
        lines.append('- Đã trích xuất lại trên cùng máy với cùng phiên bản Wikipedia và seed băm Python khác. Hai lần chạy khớp nội dung nút, cạnh, bằng chứng, ứng viên và khảo sát từng trang. Xem `replay_verification.json`.')
    lines+=['','## Mạng lõi và quan hệ bổ trợ','',
            '| Phạm vi kinh doanh | Nút có cạnh | Cạnh trực tiếp | Loại |','|---|---:|---:|---:|']
    for label,group in [
        ('Sáng lập, lãnh đạo, sở hữu, công ty con và giao dịch', [e for e in edges if e['type'] not in ('LISTED_ON','MEMBER_COMPANY_OF','CODESHARES_WITH')]),
        ('Thỏa thuận liên danh chuyến bay',[e for e in edges if e['type']=='CODESHARES_WITH']),
        ('Thành viên tập đoàn, chưa khẳng định quyền kiểm soát',[e for e in edges if e['type']=='MEMBER_COMPANY_OF']),
        ('Niêm yết trên sở giao dịch',[e for e in edges if e['type']=='LISTED_ON'])]:
        lines.append(f"| {label} | {len({e[k] for e in group for k in ('source','target')})} | {len(group)} | {len({e['type'] for e in group})} |")
    lines+=['','Một nút có thể góp mặt trong nhiều dòng. Số nút toàn mạng là số định danh duy nhất trong hợp của các dòng.','']
    for lang,d in discoveries.items():
        lines.append(f'- {lang}: {len(d.get("titles",[]))} tiêu đề trong manifest; {len({r["category"] for r in d.get("trace",[])})} thể loại đã duyệt; độ sâu {d.get("depth")}; hàng đợi còn {d.get("queue_remaining")}.')
    lines.append(f'- 100 trang thô ban đầu có phân bố loại {survey.get("pilot_types")}; không coi trang loại None là thực thể. Khảo sát cấu trúc ghi {survey.get("pilot_tables")} bảng, {survey.get("pilot_table_rows")} dấu phân cách dòng bảng; phần lớn dòng không thể coi là quan hệ kinh doanh.')
    lines.append(f'- {len(additional.get("page_keys",[]))} trang nguồn được ghi nhận kiểm tra phát triển bổ sung sau QA cấu trúc; nguồn và các bài cùng thực thể bị loại khỏi holdout. Mẫu còn lại không phải benchmark mù độc lập.')
    if tests is not None:
        lines.extend(['',f'Kiểm thử kỹ thuật: {tests.attrib.get("tests")} test, {tests.attrib.get("failures")} failures, {tests.attrib.get("errors")} errors. Đây không phải Precision của dữ liệu.'])
    lines += ['', 'Kết quả chứng minh chiến lược và bộ luật hiện tại chưa đạt quy mô yêu cầu; không chứng minh Wikipedia không thể chứa đủ dữ liệu. Không ngoại suy tuyến tính từ trung bình mỗi bài. Những giới hạn quan sát được: nhiều tên không có liên kết/bài riêng, bài trùng vi/en, thông tin chức vụ không ghi rõ đích, và các sự kiện hiếm thiếu năm hoặc chủ thể. Có thể tiếp tục bằng khám phá danh sách chuyên ngành, giải quyết hàng chờ và mở rộng đồng tham chiếu có kiểm duyệt; không được nới luật chỉ để đạt số lượng.','',
              '## Phân tích thực chạy','',f'- Thành phần liên thông: {a.get("components")}; cộng đồng Louvain: {a.get("communities")}.',
              f'- Đồ thị vô hướng đơn: {a.get("undirected_adjacencies")} cặp kề; đây là phép chiếu phân tích, không tăng số cạnh dữ liệu.',
              '- Degree và đường đi: Cypher; thành phần, Louvain, PageRank: NetworkX sau khi đọc ngược Neo4j.',
              '- Toàn bộ là mạng tích lũy lịch sử; không coi là ảnh chụp hiện tại. Chi tiết cách chiếu và hướng cạnh trong `network_analysis.json`.','',
              '## Đối chiếu bàn giao','', '| Yêu cầu | Trạng thái / bằng chứng |','|---|---|',
              '| Chỉ Wikipedia vi/en, giữ nguồn gốc | Đã thực hiện; raw/cache, revision URL và SHA256; audit kiểm hostname |',
              '| Cache, retry, rate limit, chạy tiếp | Đã chạy; cache API và chờ HTTP 429 |',
              '| Làm sạch, tách câu, NER, chuẩn hóa, quan hệ | Đã chạy bằng luật; chưa có đồng tham chiếu tổng quát |',
              '| Infobox + văn bản + bảng | Đã trích cả ba; bảng đọc tiêu đề cột và ô gộp, trường hợp chưa rõ vào hàng chờ |',
              '| Hợp nhất vi/en, tên cũ, viết tắt, đồng danh | Có liên kết ngôn ngữ/chuyển hướng/alias duy nhất; chưa kiểm chứng hết lỗi hợp nhất |',
              '| Phủ định, dự kiến, cổ phần, sáp nhập, từ nhiệm, vai trò | Có luật bảo thủ và kiểm thử hồi quy; không khẳng định bao phủ mọi cách viết |',
              '| Tách ứng viên và cạnh chấp nhận | Hai đầu ra riêng, cạnh chấp nhận có trạng thái chưa chấm |',
              '| Định nghĩa ít nhất 10 kiểu từ dữ liệu | Xem RELATIONS.md: kiểu có schema khác kiểu có quan sát; chỉ đạt khi có ≥10 kiểu quan sát |',
              '| Kiểm duyệt, Precision và CI | HTML/CSV + Wilson đã có; chưa có nhãn người kiểm tra |',
              '| Neo4j, truy vấn, kết quả và hình | Xem neo4j_verification.json, network_analysis.json và figures/ |',
              '| Cài đặt, cấu hình mẫu, mã sẵn sàng GitHub | README, .env.example, requirements.lock.txt, script đóng gói; chưa push từ xa |',
              '| Không viết báo cáo học thuật | Chỉ tài liệu kỹ thuật và kết quả thực nghiệm |','',
              'Không tuyên bố hoàn thành đồ án khi các chỉ tiêu quy mô và Precision còn thiếu.']
    (ROOT/'results/STATUS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    rows=['# Định nghĩa và loại quan hệ quan sát','', '| Loại | Chiều / kiểu nguồn → đích | Ý nghĩa | Chấp nhận | Loại bỏ / chờ | Thuộc tính | Cạnh thực tế |','|---|---|---|---|---|---|---:|']
    for name,rel in RELATIONS.items(): rows.append(f'| {name} | {"/".join(rel["source"])} → {"/".join(rel["target"])} | {rel["meaning"]} | {rel["accept_when"]} | {rel["reject_when"]} | {rel["attributes"]} | {m["edges_by_type"].get(name,0)} |')
    rows+=['','Điều kiện chung: hai đầu định danh duy nhất; bằng chứng trực tiếp; ít nhất một đầu trong phạm vi Việt Nam; loại phủ định, dự kiến và đích sai kiểu. Sự kiện phải có một năm rõ ràng. Không tạo cạnh đảo hoặc cạnh suy ra. Trường hợp bị loại/chờ được lưu cùng lý do trong candidates.jsonl.','', 'Mỗi quan sát giữ văn bản/trường Infobox/dòng bảng, locator, URL và revision, phương pháp, các mốc thời gian, tỷ lệ khi gán duy nhất và trạng thái kiểm tra. Vai trò định nghĩa ở loại cạnh và role_text nếu trích được từ văn bản. Confidence không được tự gán thành xác suất đúng.','', 'Xem docs/METHODS.md và schema.py để biết cách gộp trạng thái/sự kiện và trường hợp loại bỏ.']
    (ROOT/'results/RELATIONS.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
    print('Wrote results/STATUS.md and results/RELATIONS.md')

if __name__=='__main__': main()
