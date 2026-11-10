"""No inverse types; events require explicit dated event evidence."""
RELATIONS = {
 'FOUNDED': {'source':['Person','Organization'],'target':['Organization'],'kind':'fact','meaning':'Thực thể nguồn trực tiếp sáng lập tổ chức đích'},
 'CHAIRPERSON_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Chủ tịch HĐQT/hội đồng thành viên; không nhận phó chủ tịch'},
 'CEO_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Tổng giám đốc/CEO; không nhận giám đốc hoặc phó tổng giám đốc'},
 'BOARD_MEMBER_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Thành viên hội đồng quản trị được nêu trực tiếp'},
 'OWNS': {'source':['Person','Organization'],'target':['Organization'],'kind':'state','meaning':'Nắm giữ cổ phần/vốn; không đồng nhất với mua lại toàn doanh nghiệp'},
 'SUBSIDIARY_OF': {'source':['Organization'],'target':['Organization'],'kind':'state','meaning':'Công ty nguồn là công ty con của công ty mẹ đích'},
 'ACQUIRED': {'source':['Organization'],'target':['Organization'],'kind':'event','meaning':'Bên nguồn hoàn tất mua lại doanh nghiệp đích; không chỉ mua cổ phần'},
 'MERGED_INTO': {'source':['Organization'],'target':['Organization'],'kind':'event','meaning':'Tổ chức nguồn sáp nhập vào tổ chức đích; không suy chiều từ hợp nhất ngang hàng'},
 'DIVESTED': {'source':['Person','Organization'],'target':['Organization'],'kind':'event','meaning':'Nguồn đã thoái/bán vốn tại tổ chức đích'},
 'APPOINTED': {'source':['Organization'],'target':['Person'],'kind':'event','meaning':'Tổ chức nguồn bổ nhiệm người đích, kèm chức vụ rõ ràng'},
 'DISMISSED': {'source':['Organization'],'target':['Person'],'kind':'event','meaning':'Tổ chức nguồn miễn nhiệm người đích; không nhận từ nhiệm'},
 'ACQUIRED_STAKE_IN': {'source':['Person','Organization'],'target':['Organization'],'kind':'event','meaning':'Đã mua cổ phần/vốn trong doanh nghiệp đích; chỉ tạo sự kiện này, không tự suy thêm OWNS'},
 'RESIGNED_FROM': {'source':['Person'],'target':['Organization'],'kind':'event','meaning':'Người nguồn tự từ nhiệm chức vụ ở doanh nghiệp đích; không coi là miễn nhiệm'},
 'PRESIDENT_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Chức danh President của doanh nghiệp; không suy ra CEO hoặc chủ tịch HĐQT'},
 'VICE_CHAIRPERSON_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Phó chủ tịch HĐQT/hội đồng thành viên; giữ nguyên cấp phó, không coi là chủ tịch'},
 'DEPUTY_CEO_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Phó tổng giám đốc/deputy CEO; không coi là CEO'},
 'DIRECTOR_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Giám đốc doanh nghiệp được nêu bằng chức danh Giám đốc; không đồng nhất với tổng giám đốc hoặc giám đốc bộ phận'},
 'CFO_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Giám đốc tài chính/CFO của doanh nghiệp, được nêu trực tiếp'},
 'COO_OF': {'source':['Person'],'target':['Organization'],'kind':'state','meaning':'Giám đốc vận hành/COO của doanh nghiệp, được nêu trực tiếp'},
}

RULE_DETAILS = {
 'FOUNDED': ('Trường founder hoặc mệnh đề founded by/sáng lập có chủ thể xác định', 'Chỉ có năm thành lập; người tài trợ; đổi tên hoặc kế thừa không phải sáng lập', 'mentioned_years, date_mentions, foundation_date_text nếu trường Infobox cung cấp'),
 'CHAIRPERSON_OF': ('Chức danh chairman/chairperson/chủ tịch gắn rõ doanh nghiệp', 'Phó chủ tịch; chủ tịch nước/tỉnh; chức danh của công ty khác; ngữ cảnh chưa phân giải', 'role_text, temporal_status, mentioned_years, date_mentions'),
 'CEO_OF': ('CEO/chief executive officer/tổng giám đốc gắn rõ doanh nghiệp', 'Giám đốc, giám đốc bộ phận, phó tổng giám đốc hoặc chức danh công ty khác', 'role_text, temporal_status, mentioned_years, date_mentions'),
 'BOARD_MEMBER_OF': ('Nêu trực tiếp thành viên HĐQT và doanh nghiệp', 'Suy từ việc giữ CEO/chủ tịch; ban quản lý không phải HĐQT', 'role_text, temporal_status, mentioned_years, date_mentions'),
 'OWNS': ('Trường owner hoặc phát biểu nắm giữ cổ phần/vốn', 'Suy ngược từ công ty con; mua cổ phần chưa hoàn tất; trung gian qua công ty khác chưa rõ', 'ownership_percent khi gán duy nhất, temporal_status, mentioned_years'),
 'SUBSIDIARY_OF': ('Trường parent/subsidiaries hoặc mệnh đề công ty con của', 'Parent liệt kê nhiều cổ đông hoặc tỷ lệ ≤50%; quan hệ hợp tác; nhãn hiệu không phải công ty', 'temporal_status, mentioned_years, date_mentions'),
 'ACQUIRED': ('Chủ thể đã mua lại doanh nghiệp, có năm rõ ràng', 'Dự kiến/thỏa thuận; chỉ mua cổ phần, nhà máy, thương hiệu, tài sản hoặc bộ phận', 'event_year, date_mentions'),
 'MERGED_INTO': ('Merged into/sáp nhập vào chỉ rõ bên nhập và bên nhận, có năm', 'Merged with/hợp nhất ngang hàng không rõ chiều; mua lại', 'event_year, date_mentions'),
 'DIVESTED': ('Đã thoái hoặc bán vốn tại một doanh nghiệp, có năm', 'Kế hoạch thoái vốn; bán sản phẩm/tài sản; không rõ doanh nghiệp đích', 'event_year, date_mentions; tỷ lệ giữ trong trích đoạn nếu chưa gán'),
 'APPOINTED': ('Tổ chức trực tiếp bổ nhiệm người, có chức danh và năm', 'Chỉ nói đang giữ chức; bầu cử không phải bổ nhiệm; tổ chức bổ nhiệm không xác định', 'event_year, date_mentions, role_text'),
 'DISMISSED': ('Tổ chức trực tiếp miễn nhiệm người, có chức danh và năm', 'Từ chức/từ nhiệm; tạm đình chỉ; chỉ hết nhiệm kỳ', 'event_year, date_mentions, role_text'),
 'ACQUIRED_STAKE_IN': ('Mua tỷ lệ cổ phần cụ thể của doanh nghiệp, có năm', 'Mua cả công ty; chưa hoàn tất; sở hữu chung không nêu giao dịch', 'event_year, date_mentions, ownership_percent'),
 'RESIGNED_FROM': ('Người trực tiếp từ nhiệm khỏi tổ chức, có năm', 'Bị miễn nhiệm; bị sa thải; tạm đình chỉ; tên người chưa phân giải', 'event_year, date_mentions; chức vụ giữ trong trích đoạn'),
 'PRESIDENT_OF': ('President của doanh nghiệp được nêu nguyên văn', 'Vice president; tổng thống; tự đồng nhất President với CEO/Chairman', 'role_text, temporal_status, mentioned_years, date_mentions'),
 'VICE_CHAIRPERSON_OF': ('Nêu phó chủ tịch/vice chairman và doanh nghiệp rõ ràng', 'Chủ tịch; phó chủ tịch cơ quan công quyền; tự suy thêm thành viên HĐQT', 'role_text, temporal_status, mentioned_years'),
 'DEPUTY_CEO_OF': ('Nêu phó tổng giám đốc/deputy CEO hoặc deputy general director', 'CEO; phó giám đốc không có chữ tổng; trợ lý CEO', 'role_text, temporal_status, mentioned_years'),
 'DIRECTOR_OF': ('Nêu Giám đốc gắn trực tiếp doanh nghiệp, không có định ngữ bộ phận', 'Tổng/phó giám đốc; giám đốc phòng/ban; tự suy từ chữ director tiếng Anh nhập nhằng', 'role_text, temporal_status, mentioned_years'),
 'CFO_OF': ('Nêu CFO/chief financial officer/giám đốc tài chính', 'Phó CFO; phó tổng giám đốc phụ trách tài chính; giám đốc nói chung', 'role_text, temporal_status, mentioned_years'),
 'COO_OF': ('Nêu COO/chief operating officer/giám đốc vận hành', 'Phó COO; giám đốc điều hành không rõ là COO; CEO', 'role_text, temporal_status, mentioned_years'),
}
for relation, (accept,reject,attrs) in RULE_DETAILS.items():
    RELATIONS[relation].update(accept_when=accept,reject_when=reject,attributes=attrs)

ROLE_PATTERNS = [
 ('CHAIRPERSON_OF',r'(?<!vice )\b(?:chairman|chairwoman|chairperson)\b|chủ tịch(?: hội đồng quản trị| HĐQT| hội đồng thành viên)?'),
 ('CEO_OF',r'\bCEO\b|chief executive officer|general director|tổng giám đốc'),
 ('BOARD_MEMBER_OF',r'board member|member of (?:the )?board|thành viên (?:hội đồng quản trị|HĐQT)'),
 ('PRESIDENT_OF',r'\bpresident\b'),
 ('VICE_CHAIRPERSON_OF',r'\bvice[- ](?:chairman|chairwoman|chairperson)\b|phó chủ tịch(?: hội đồng quản trị| HĐQT| hội đồng thành viên)?'),
 ('DEPUTY_CEO_OF',r'\bdeputy (?:CEO|chief executive officer|general director)\b|phó tổng giám đốc'),
 ('DIRECTOR_OF',r'giám đốc'),
 ('CFO_OF',r'\bCFO\b|chief financial officer|giám đốc tài chính'),
 ('COO_OF',r'\bCOO\b|chief operating officer|giám đốc vận hành'),
]
