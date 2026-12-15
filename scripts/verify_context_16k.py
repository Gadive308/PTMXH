"""Local context compatibility check. No training, prompt changes or writes to the graph."""
import argparse
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
from threading import Thread
from time import perf_counter
from unittest.mock import patch

import psutil
import requests

from scripts.evaluate_chatbot_answers import load_cases, reference, validate_paths
from scripts.evaluate_semantic_understanding import FIXTURES, TracedCore, load_split
from scripts.semantic_reference import ROOT, checked_reference, sha256
from scripts.semantic_scoring import score
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.database import GraphConnection
from vnbizgraph.chatbot.service import ChatbotService


def controlled_history(service, key):
    """Synthetic prior profile requests, using only the real entity binding of the live prefix."""
    seed, = service.memory.recent(key, limit=1)
    assert not seed.incomplete and seed.entity_ids and seed.intent == "entity_info"
    topics = (
        ("tên pháp lý", "tên thương mại", "các cách viết tắt của doanh nghiệp"),
        ("trụ sở đăng ký", "văn phòng giao dịch", "địa chỉ cơ sở sản xuất"),
        ("tư cách pháp nhân", "loại hình tổ chức", "thông tin về đăng ký kinh doanh"),
        ("lĩnh vực kinh doanh", "năng lực nghiên cứu", "sản phẩm chủ lực"),
        ("cơ cấu tổ chức", "các phòng ban", "phạm vi trách nhiệm của bộ phận điều hành"),
        ("vốn điều lệ", "nguồn vốn đầu tư", "quy mô từng dự án"),
        ("công nghệ pin", "thiết kế tế bào pin", "ứng dụng trong giao thông"),
        ("cơ sở thử nghiệm", "tiêu chuẩn chất lượng", "năng lực kiểm định"),
        ("thị trường trong nước", "hoạt động xuất khẩu", "phạm vi phân phối"),
        ("dây chuyền sản xuất", "công suất thiết kế", "sản lượng thực tế"),
        ("nhân sự kỹ thuật", "chương trình đào tạo", "quy mô lao động"),
        ("mạng lưới cung ứng", "nguyên liệu đầu vào", "khả năng tự chủ linh kiện"),
        ("hồ sơ sáng chế", "hoạt động phát triển sản phẩm", "quyền sở hữu công nghệ"),
        ("thu hồi pin", "quy trình tái chế", "tác động môi trường"),
        ("danh mục dự án", "tiến độ triển khai", "địa bàn hoạt động"),
        ("nguồn gốc tên gọi", "cách nhận diện thực thể", "khả năng trùng tên trong dữ liệu"),
    )
    for a, b, c in topics:
        question = (
            f"Trong phần giới thiệu VinES, có thể xác định những gì về {a}, {b} và {c}? "
            f"Tôi cần phân biệt dữ kiện về {a} với các thông tin chỉ đề cập đến {b}. "
            f"Nếu một nguồn mô tả {c} mà không nói rõ tên tổ chức, có đủ căn cứ để gắn nội dung đó cho VinES không? "
            "Hãy tách thông tin nhận dạng trên nút tổ chức khỏi nội dung của bài viết dẫn nguồn, ghi rõ tên gọi "
            "được sử dụng trong mỗi tài liệu và dấu hiệu để nhận biết hai tên cùng chỉ một pháp nhân. "
            f"Khi tổng hợp mục {a}, hãy phân biệt phần kiểm tra được trực tiếp, phần thiếu chứng cứ độc lập "
            f"và các điểm cần đối chiếu thêm liên quan đến {b} hoặc {c}. "
            "Nếu hồ sơ chỉ có tên và loại thực thể thì có thể kết luận đến đâu về doanh nghiệp này?"
        )
        service.memory.append(key, replace(seed, question=question))


def sample(proc, samples):
    for line in proc.stdout:
        used, total, gpu = map(int, line.split(","))
        vm = psutil.virtual_memory()
        rss = sum(p.info["memory_info"].rss for p in psutil.process_iter(["name", "memory_info"])
                  if p.info["name"] in ("ollama.exe", "llama-server.exe") and p.info["memory_info"])
        samples.append(dict(vram_mib=used, vram_total_mib=total, gpu_busy_pct=gpu,
                            ram_mib=(vm.total-vm.available) >> 20, ram_total_mib=vm.total >> 20,
                            ollama_rss_mib=rss >> 20))


def measure(service, key, question, samples):
    core = service.core
    base = core.settings.ollama_base_url.rstrip("/")
    calls = []
    original = requests.Session.request

    def trace(session, method, url, **kwargs):
        if url not in (base+"/api/chat", base+"/api/generate"):
            return original(session, method, url, **kwargs)
        start = perf_counter()
        response = original(session, method, url, **kwargs)
        elapsed = round((perf_counter()-start)*1000, 1)
        body = response.json()
        calls.append(dict(stage="QU" if url.endswith("generate") else "AG", payload=kwargs["json"],
                          ms=elapsed, input=body.get("prompt_eval_count"), output=body.get("eval_count"),
                          stop=body.get("done_reason"), load_ms=round(body.get("load_duration", 0)/1e6, 1)))
        return response

    index = len(samples)
    with patch.object(requests.Session, "request", trace):
        start = perf_counter()
        response = service.ask(key, question)
        elapsed = round((perf_counter()-start)*1000, 1)
    section = samples[index:]
    peak = {k:max(s[k] for s in section) for k in section[0]} if section else {}
    r = core.last
    tok = core.understanding.model.tokenizer
    tok.verify()
    for call in calls:
        payload = call.pop("payload")
        opts = payload["options"]
        expected = (tok.count_prompt(payload["prompt"]) if call["stage"] == "QU"
                    else tok.count(*(m["content"] for m in payload["messages"])))
        call.update(expected=expected, num_ctx=opts["num_ctx"], num_predict=opts["num_predict"],
                    matched=expected == call["input"] and call["stop"] == "stop"
                    and expected + opts["num_predict"] + core.settings.context_safety_margin <= opts["num_ctx"])
    d, answer = r.context.diagnostics, r.answer
    memory = json.loads(r.context.text or "{}").get("conversation_context", "")
    return dict(key=key, question=question, resolved=response.resolved_question, calls=calls,
                total_ms=elapsed, qu_ms=round(r.latency_ms.get("understanding", 0), 1),
                pack_ms=round(d.elapsed_ms, 1), ag_ms=round(answer.latency_ms, 1), samples=len(section), peak=peak,
                history=[r.history_available,r.understanding_history_used,len(memory.splitlines())],
                paths=[d.retrieved_paths,len(d.retained_paths),len(answer.coverage.answered_paths)],
                evidence=[d.selected_evidence_count,d.packed_evidence_count], reasons=d.reasons,
                citations=len(answer.citations), validation=answer.validation, method=answer.method,
                status=r.status, error=vars(r.error) if r.error else None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cfg = Settings.load()
    base = cfg.ollama_base_url.rstrip("/")
    if base != "http://127.0.0.1:11434":
        raise ValueError("Local Ollama required")
    meta, cases = load_split(FIXTURES/"semantic_development.json", ROOT/"results/semantic_v2_manifest.json")
    cases = {c["id"]:c for c in cases}
    report = dict(start_utc=datetime.now(timezone.utc).isoformat(), fixture=meta["fixture_sha256"],
                  script=sha256(Path(__file__)), config=cfg.model_dump(include={
                      "model_name","model_context_length","model_temperature","model_max_retries","model_timeout_seconds",
                      "understanding_output_reserve","answer_output_reserve","context_safety_margin",
                      "session_history_turns","memory_budget_tokens","max_query_results","max_hops"}),
                  ollama=requests.get(base+"/api/version", timeout=5).json(), rows=[])
    with args.output.open("x", encoding="utf-8") as stream, GraphConnection(cfg) as db:
        service = ChatbotService(TracedCore(db, cfg))
        service.ask("warmup", "VinFast là tổ chức nào?")
        ps = requests.get(base+"/api/ps", timeout=5).json()
        model = next(m for m in ps["models"] if m["name"] == cfg.model_name)
        report["loaded"] = {k:model[k] for k in ("name","digest","size","size_vram","context_length")}
        report["ps"] = subprocess.check_output(["ollama", "ps"], text=True).strip()
        print(report["ps"], flush=True)
        samples = []
        proc = subprocess.Popen(["nvidia-smi","--query-gpu=memory.used,memory.total,utilization.gpu",
                                 "--format=csv,noheader,nounits","-lms","500"], stdout=subprocess.PIPE,
                                text=True, creationflags=subprocess.CREATE_NO_WINDOW)
        thread = Thread(target=sample, args=(proc, samples), daemon=True)
        thread.start()
        try:
            for key in ("SD003", "SD023", "SD018", "SD038", "SD040", "SD041", "SD041-long", "SD003-repeat"):
                case = cases[key.split("-")[0]]
                refs = checked_reference(db, case)
                for prefix in case["prefix_questions"]:
                    prefix_row = measure(service, key, prefix, samples)
                    prefix_row["key"] += "-prefix"
                    report["rows"].append(prefix_row)
                if key.endswith("-long"):
                    controlled_history(service, key)
                    for turn in service.memory.recent(key, limit=cfg.session_history_turns):
                        service.memory.append("profile", turn)
                    profile = measure(service, "profile", "Công ty đó là tổ chức nào?", samples)
                    r = service.core.last
                    profile["profile_ok"] = bool(r.status == "success" and r.understanding.intent == "entity_info"
                                                 and set(r.answer.entity_ids) == {b["id"] for b in case["semantic"]["bindings"]})
                    report["rows"].append(profile)
                    print("profile", profile["status"], profile["history"], profile["calls"], flush=True)
                row = measure(service, key, case["question"], samples)
                judged = score(case, service.core.last, db, refs)
                row.update({k:judged[k] for k in ("observed","checks","failures","unsupported","review")})
                report["rows"].append(row)
                print(key, row["status"], row["history"], row["paths"], row["checks"]["end_to_end"],
                      [(c["stage"],c["input"],c["output"],c["matched"]) for c in row["calls"]], flush=True)
            case = next(c for c in load_cases("known") if c["id"] == "06A")
            ref = reference(db, case, datetime.now().year)
            heavy = measure(service, case["id"], case["question"], samples)
            heavy["failures"] = list(ref["evidence_problems"])
            validate_paths(db, case, service.core.last, ref["rows"],
                           lambda ok, msg: None if ok else heavy["failures"].append(msg))
            report["rows"].append(heavy)
            print("06A", heavy["status"], heavy["paths"], heavy["calls"], heavy["failures"], flush=True)
        finally:
            proc.terminate()
            proc.wait(timeout=5)
            thread.join(timeout=3)
            report["end_utc"] = datetime.now(timezone.utc).isoformat()
            json.dump(report, stream, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
