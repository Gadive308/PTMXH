"""Update the statistics in docs/BaoCao_DoAn_ChuDe10.docx to the latest run."""
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

DOC = "docs/BaoCao_DoAn_ChuDe10.docx"
d = Document(DOC)


def set_para(p, text):
    if not p.runs:
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(13)
        return
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)


def set_cell(cell, text, header=False):
    p = cell.paragraphs[0]
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    r = p.add_run(str(text))
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)
    r.font.bold = header
    if header:
        from docx.shared import RGBColor
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if header else p.alignment


def set_table(t, headers, rows):
    # ensure row count
    while len(t.rows) - 1 < len(rows):
        t.add_row()
    while len(t.rows) - 1 > len(rows):
        tr = t.rows[-1]._element
        tr.getparent().remove(tr)
    for i, h in enumerate(headers):
        set_cell(t.rows[0].cells[i], h, header=True)
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            set_cell(t.rows[ri].cells[ci], val)


# ---------- Section 2.3 text ----------
set_para(d.paragraphs[27],
         "Cạnh thể hiện một quan hệ kinh doanh có ý nghĩa cụ thể giữa hai thực thể, được trích xuất trực tiếp "
         "từ bằng chứng trong văn bản nguồn (câu văn, trường Infobox hoặc dòng bảng). Hệ thống định nghĩa 21 loại "
         "quan hệ trong schema, trong đó 20 loại hiện có dữ liệu quan sát thực tế (vượt yêu cầu tối thiểu 10 loại). "
         "Ba nhóm quan hệ chính:")
set_para(d.paragraphs[28],
         "Quan hệ sáng lập và sở hữu: FOUNDED (sáng lập), OWNS (nắm giữ vốn/cổ phần), SUBSIDIARY_OF (công ty con – "
         "công ty mẹ), MEMBER_COMPANY_OF (thành viên tập đoàn), LISTED_ON (niêm yết tại sở giao dịch).")
set_para(d.paragraphs[29],
         "Quan hệ điều hành/giữ chức vụ: CHAIRPERSON_OF, CEO_OF, DEPUTY_CEO_OF, DIRECTOR_OF, CFO_OF, COO_OF, "
         "VICE_CHAIRPERSON_OF, BOARD_MEMBER_OF, PRESIDENT_OF.")
set_para(d.paragraphs[30],
         "Quan hệ sự kiện (có mốc năm rõ ràng): ACQUIRED (thâu tóm), MERGED_INTO (sáp nhập), DIVESTED (thoái vốn), "
         "ACQUIRED_STAKE_IN (mua cổ phần), INVESTED_IN (đầu tư vốn), APPOINTED (bổ nhiệm), DISMISSED (miễn nhiệm), "
         "RESIGNED_FROM (từ nhiệm), PARTNERED_WITH (hợp tác), CODESHARES_WITH (liên danh chuyến bay).")

# ---------- Section 5.1 ----------
set_para(d.paragraphs[88],
         "Số liệu tổng hợp từ đợt chạy mới nhất (sinh lúc 15:15 ngày 11/11/2026, lưu trong results/metrics.json):")
set_table(d.tables[3],
          ["Chỉ tiêu", "Giá trị", "Ghi chú"],
          [["Số trang đã tải", "9.441", "en: 3.694, vi: 5.747"],
           ["Thực thể định kiểu (trước lọc cạnh)", "7.408", "gồm cả trang phụ trợ"],
           ["Phép hợp nhất vi ↔ en", "381", "qua liên kết ngôn ngữ"],
           ["Nút được chấp nhận", "2.662", "Person: 841, Organization: 1.821"],
           ["Cạnh được chấp nhận", "2.754", "theo luật, đã kiểm toán kỹ thuật"],
           ["Số loại quan hệ có dữ liệu", "20", "yêu cầu tối thiểu 10"],
           ["Bằng chứng dạng văn xuôi", "572", "các nhóm bằng chứng có thể giao nhau"],
           ["Bằng chứng dạng bảng", "1.041", ""],
           ["Bằng chứng dạng danh sách", "540", ""],
           ["Nút không có bài riêng", "2.115", "được nêu tên trong nguồn"],
           ["Bản ghi bằng chứng", "12.504", ""],
           ["Đề xuất quan sát", "12.783", "gồm cả trạng thái chờ kiểm tra"],
           ["Cạnh tập phát triển / đánh giá", "1.694 / 1.060", "tách để chấm Precision"]])

set_table(d.tables[4],
          ["Yêu cầu", "Thực tế", "Trạng thái"],
          [["Tối thiểu 2.000 nút", "2.662", "Đạt"],
           ["Tối thiểu 5.000 cạnh", "2.754", "Chưa đạt"],
           ["Tối thiểu 10 loại quan hệ", "20 loại", "Đạt"],
           ["Precision > 90%", "100% (CI 95%: 99,15–100%)", "Đạt (chấm hỗ trợ AI, chưa kiểm duyệt độc lập)"]])

# ---------- Section 5.2 ----------
set_para(d.paragraphs[93],
         "Nhận xét: LISTED_ON (778 cạnh) và SUBSIDIARY_OF (530 cạnh) chiếm tỉ trọng lớn nhất, phản ánh hai cấu trúc "
         "dễ trích xuất nhất (bảng niêm yết sở giao dịch và quan hệ công ty mẹ – công ty con từ Infobox/danh sách). "
         "Các quan hệ điều hành (chủ tịch, CEO, phó tổng giám đốc…) cộng lại chiếm phần lớn số còn lại. Các sự kiện "
         "hiếm (M&A, thoái vốn, bổ nhiệm/miễn nhiệm) có số cạnh thấp do yêu cầu khắt khe về năm và chủ thể rõ ràng.")
set_table(d.tables[5],
          ["Loại quan hệ", "Số cạnh", "Loại quan hệ", "Số cạnh"],
          [["LISTED_ON (niêm yết)", "778", "MEMBER_COMPANY_OF (thành viên)", "54"],
           ["SUBSIDIARY_OF (công ty con)", "530", "BOARD_MEMBER_OF (thành viên HĐQT)", "42"],
           ["CHAIRPERSON_OF (chủ tịch)", "333", "CODESHARES_WITH (liên danh bay)", "25"],
           ["CEO_OF (tổng giám đốc)", "304", "PRESIDENT_OF", "12"],
           ["DEPUTY_CEO_OF (phó tổng GĐ)", "230", "CFO_OF", "9"],
           ["FOUNDED (sáng lập)", "191", "ACQUIRED_STAKE_IN (mua cổ phần)", "5"],
           ["OWNS (nắm giữ vốn)", "90", "COO_OF", "5"],
           ["DIRECTOR_OF (giám đốc)", "73", "DIVESTED (thoái vốn)", "3"],
           ["VICE_CHAIRPERSON_OF (phó chủ tịch)", "66", "APPOINTED (bổ nhiệm)", "2"],
           ["", "", "MERGED_INTO / ACQUIRED", "1 / 1"]])

# ---------- Section 5.3 ----------
set_para(d.paragraphs[95],
         "Kết quả phân tích được chạy trên đồ thị đã nhập vào Neo4j (2.662 nút / 2.754 cạnh, idempotent):")
set_table(d.tables[6],
          ["Chỉ số", "Giá trị"],
          [["Số thành phần liên thông", "231"],
           ["Số cộng đồng (thuật toán Louvain)", "263"],
           ["Thành phần lớn nhất", "1.571 nút"],
           ["Cạnh vô hướng đơn (gộp quan hệ song song)", "2.502"]])
set_table(d.tables[7],
          ["Nút", "Bậc"],
          [["Sở Giao dịch Chứng khoán Hà Nội", "430"],
           ["Sở Giao dịch Chứng khoán TP. Hồ Chí Minh", "351"],
           ["Vietnam Airlines", "104"],
           ["Công ty TNHH THACO AUTO", "71"],
           ["Tập đoàn Công nghiệp – Năng lượng Quốc gia Việt Nam", "55"],
           ["VietJet Air", "53"],
           ["Tập đoàn Công nghiệp – Viễn thông Quân đội (Viettel)", "38"],
           ["Tập đoàn Vingroup", "36"],
           ["Ngân hàng TMCP Ngoại thương Việt Nam (Vietcombank)", "33"],
           ["Tập đoàn Điện lực Việt Nam (EVN)", "30"]])
set_table(d.tables[8],
          ["Nút", "PageRank"],
          [["Sở Giao dịch Chứng khoán Hà Nội", "0.0681"],
           ["Sở Giao dịch Chứng khoán TP. Hồ Chí Minh", "0.0659"],
           ["Vietnam Airlines", "0.0173"],
           ["Công ty cổ phần Tập đoàn Trường Hải", "0.0165"],
           ["Công ty TNHH THACO AUTO", "0.0105"],
           ["Tập đoàn Công nghiệp – Năng lượng Quốc gia Việt Nam", "0.0102"],
           ["PetroVietnam Insurance", "0.0088"],
           ["Tập đoàn Vingroup", "0.0084"],
           ["Tập đoàn Điện lực Việt Nam (EVN)", "0.0073"],
           ["VietJet Air", "0.0071"]])

# ---------- Section 6.1 ----------
set_para(d.paragraphs[105],
         "Xây dựng thành công pipeline thu thập – trích xuất – lưu trữ – phân tích có thể tái chạy, với mã nguồn "
         "mô-đun rõ ràng và 131 test case kiểm thử hồi quy đều vượt qua.")
set_para(d.paragraphs[106],
         "Thu thập được 9.441 bài Wikipedia (vi/en) có nguồn gốc truy vết được (pageid, revid, SHA256).")
set_para(d.paragraphs[107],
         "Định nghĩa và trích xuất được 20 loại quan hệ có dữ liệu thực tế, vượt yêu cầu tối thiểu 10 loại, bao phủ "
         "đầy đủ các quan hệ mà đề tài yêu cầu (sáng lập, thâu tóm/sáp nhập, thoái vốn, điều hành, niêm yết, liên danh).")
set_para(d.paragraphs[109],
         "Xây dựng bộ công cụ đánh giá Precision (review.html + CSV + khoảng tin cậy Wilson) và chấm mẫu 450 cạnh; "
         "kết quả sơ bộ 100% (CI 95%: 99,15–100%).")

# ---------- Section 6.2 ----------
set_para(d.paragraphs[111],
         "Quy mô: đã đạt 2.662/2.000 nút, nhưng cạnh mới đạt 2.754/5.000 (55%).")
set_para(d.paragraphs[112],
         "Precision 100% trên mẫu 450 cạnh là kết quả chấm hỗ trợ bởi AI, chưa phải kiểm duyệt độc lập của con người; "
         "cần người kiểm tra độc lập rà lại trước khi công bố chính thức.")
set_para(d.paragraphs[113],
         "Kiểm toán dữ liệu (audit) đã PASS trên toàn bộ 2.662 nút / 2.754 cạnh; các cạnh mang trạng thái "
         "accepted_rule_unreviewed, chưa kiểm chứng ngữ nghĩa độc lập.")

# ---------- Appendix table ----------
set_para(d.paragraphs[133],
         "Ghi chú: số cạnh lấy từ bản thống kê mới nhất (results/metrics.json). Cả 20 loại đều có quan sát thực tế; "
         "các sự kiện hiếm (ACQUIRED, APPOINTED, MERGED_INTO, DIVESTED) có số cạnh thấp do điều kiện trích khắt khe.")
set_table(d.tables[9],
          ["Loại", "Chiều (nguồn → đích)", "Ý nghĩa", "Cạnh"],
          [["LISTED_ON", "Org → Org", "Niêm yết tại sở giao dịch", "778"],
           ["SUBSIDIARY_OF", "Org → Org", "Công ty con của công ty mẹ", "530"],
           ["CHAIRPERSON_OF", "Person → Org", "Chủ tịch HĐQT/hội đồng thành viên", "333"],
           ["CEO_OF", "Person → Org", "Tổng giám đốc / CEO", "304"],
           ["DEPUTY_CEO_OF", "Person → Org", "Phó tổng giám đốc", "230"],
           ["FOUNDED", "Person/Org → Org", "Sáng lập tổ chức đích", "191"],
           ["OWNS", "Person/Org → Org", "Nắm giữ cổ phần/vốn", "90"],
           ["DIRECTOR_OF", "Person → Org", "Giám đốc", "73"],
           ["VICE_CHAIRPERSON_OF", "Person → Org", "Phó chủ tịch HĐQT", "66"],
           ["MEMBER_COMPANY_OF", "Org → Org", "Thành viên tập đoàn", "54"],
           ["BOARD_MEMBER_OF", "Person → Org", "Thành viên HĐQT", "42"],
           ["CODESHARES_WITH", "Org → Org", "Thỏa thuận liên danh chuyến bay", "25"],
           ["PRESIDENT_OF", "Person → Org", "Chức danh President", "12"],
           ["CFO_OF", "Person → Org", "Giám đốc tài chính", "9"],
           ["ACQUIRED_STAKE_IN", "Person/Org → Org", "Mua cổ phần/vốn", "5"],
           ["COO_OF", "Person → Org", "Giám đốc vận hành", "5"],
           ["DIVESTED", "Person/Org → Org", "Thoái/bán vốn", "3"],
           ["APPOINTED", "Org → Person", "Bổ nhiệm (có chức danh, năm)", "2"],
           ["MERGED_INTO", "Org → Org", "Sáp nhập vào tổ chức đích", "1"],
           ["ACQUIRED", "Org → Org", "Hoàn tất mua lại doanh nghiệp", "1"]])

d.save(DOC)
print("updated", DOC)
