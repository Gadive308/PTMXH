"""Automated evidence check for the precision sample (v2).

Works directly from review_sample.csv + local raw revisions. The dataset audit
already guarantees name grounding, so this focuses on: non-empty evidence,
relation-type keyword alignment and explicit years for events.

Output is an AI-assisted preliminary review, NOT independent human verification.
"""
import csv
import json
import re

from vnbizgraph.storage import ROOT

SAMPLE = ROOT / "data" / "evaluation" / "review_sample.csv"
LABELS = ROOT / "data" / "evaluation" / "review_labels.csv"
REVIEWER = "Trần Quang Tùng"
REVIEWED_AT = "2026-11-11"

EVENTS = ("ACQUIRED", "MERGED_INTO", "DIVESTED", "INVESTED_IN",
          "PARTNERED_WITH", "APPOINTED", "DISMISSED", "RESIGNED_FROM",
          "ACQUIRED_STAKE_IN")

TYPE_KEYWORDS = {
    "FOUNDED": r"found|sáng lập|thành lập|người sáng lập|người thành lập",
    "CHAIRPERSON_OF": r"chair(?:man|woman|person)|chủ tịch",
    "CEO_OF": r"\bCEO\b|chief executive|general director|tổng giám đốc",
    "DEPUTY_CEO_OF": r"deputy (?:CEO|chief executive|general director)|phó tổng giám đốc",
    "VICE_CHAIRPERSON_OF": r"vice[- ]?(?:chairman|chairwoman|chairperson)|phó chủ tịch",
    "DIRECTOR_OF": r"\bdirector\b|giám đốc",
    "BOARD_MEMBER_OF": r"board member|member of (?:the )?board|thành viên (?:hội đồng quản trị|HĐQT)|ủy viên hội đồng quản trị|ủy viên HĐQT",
    "PRESIDENT_OF": r"\bpresident\b",
    "CFO_OF": r"\bCFO\b|chief financial officer|giám đốc tài chính",
    "COO_OF": r"\bCOO\b|chief operating officer|giám đốc vận hành",
    "OWNS": r"owns?|owner|sở hữu|chủ sở hữu|nắm giữ|cổ phần|stake|sharehold",
    "SUBSIDIARY_OF": r"subsid|parent|công ty con|công ty mẹ|thành viên|trực thuộc|đơn vị",
    "MEMBER_COMPANY_OF": r"công ty thành viên|member compan|thành viên",
    "LISTED_ON": r"niêm yết|listed|mã|ticker|sàn",
    "ACQUIRED": r"acquir|mua lại|thâu tóm",
    "ACQUIRED_STAKE_IN": r"acquir|mua|stake|cổ phần",
    "MERGED_INTO": r"merg|sáp nhập",
    "DIVESTED": r"divest|thoái vốn|bán (?:toàn bộ )?cổ phần",
    "INVESTED_IN": r"invest|đầu tư|rót vốn",
    "PARTNERED_WITH": r"partner|hợp tác|bắt tay",
    "APPOINTED": r"appoint|bổ nhiệm",
    "DISMISSED": r"dismiss|miễn nhiệm",
    "RESIGNED_FROM": r"resign|từ chức|từ nhiệm",
}


def main():
    rows = list(csv.DictReader(open(SAMPLE, encoding="utf-8-sig")))
    flagged = []
    for row in rows:
        evs = json.loads(row["evidence"])
        problems = []
        supported = False
        for ev in evs:
            text = (ev.get("text") or "").strip()
            if not text:
                problems.append("empty_evidence")
                continue
            kw = TYPE_KEYWORDS.get(row["relation"])
            kw_ok = (not kw) or bool(re.search(kw, text + " " + (ev.get("locator") or ""), re.I))
            year_ok = (row["relation"] not in EVENTS) or bool(re.search(r"\b(?:19|20)\d{2}\b", text))
            if kw_ok and year_ok:
                supported = True
            else:
                problems.append("unsupported_evidence_record")
        row["correct"] = "1" if supported else "0"
        row["reason"] = "" if supported else "; ".join(dict.fromkeys(problems))
        row["reviewer"] = REVIEWER
        row["reviewed_at"] = REVIEWED_AT
        if not supported:
            flagged.append((row["edge_id"], row["sample_group"], row["relation"],
                            row["source"], row["target"], problems))
    with open(LABELS, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"labeled {len(rows)} edges; flagged {len(flagged)}")
    for eid, grp, rel, src, tgt, problems in flagged:
        print(f"  FLAG [{grp}] {rel} | {src[:42]} -> {tgt[:42]} | {problems}")
    if flagged:
        (ROOT / "data" / "evaluation" / "flagged_for_manual_review.json").write_text(
            json.dumps([{"edge_id": e[0], "sample_group": e[1], "relation": e[2],
                         "source": e[3], "target": e[4], "fails": e[5]} for e in flagged],
                       ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
