"""Run one question through the core and expose the actual stages for inspection."""
import argparse
from dataclasses import asdict
import json

from .config import Settings
from .database import GraphConnection
from .orchestrator import GraphRAGOrchestrator
from .service import ChatbotService


class CoreInspector(GraphRAGOrchestrator):
    def inspect(self, question):
        result = self.run(question)
        plan = result.plan.model_dump(mode="json") if result.plan else None
        compiled = result.execution.compiled if result.execution else None
        trace = dict(question=question,
                    understanding=result.understanding.model_dump(mode="json") if result.understanding else None,
                    linking=plan["links"] if plan else None, plan=plan,
                    compiled=asdict(compiled) if compiled else None,
                    retrieval=asdict(result.retrieval) if result.retrieval else None,
                    error=asdict(result.error) if result.error else None)
        if result.evidence:
            trace["evidence"] = asdict(result.evidence)
            trace["evidence"]["evaluated_at"] = result.evidence.evaluated_at.isoformat()
        if result.context:
            trace["context"] = asdict(result.context)
        return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?")
    parser.add_argument("--answer", action="store_true", help="Hiển thị câu trả lời và nguồn dẫn")
    parser.add_argument("--chat", action="store_true", help="Xuất câu trả lời và đồ thị theo phiên")
    parser.add_argument("--follow-up", action="append", default=[], help="Câu tiếp theo trong cùng phiên --chat")
    args = parser.parse_args()
    question = args.question if args.question is not None else input("Câu hỏi: ")
    settings = Settings.load()
    with GraphConnection(settings) as graph:
        inspector = CoreInspector(graph, settings)
        if args.chat:
            service = ChatbotService(inspector)
            for turn in (question, *args.follow_up):
                print(json.dumps(service.ask("cli", turn).to_dict(), ensure_ascii=False))
            return 0
        if args.answer:
            result = inspector.answer(question)
            print(json.dumps(asdict(result.answer), ensure_ascii=False, indent=2))
            return int(result.error is not None)
        trace = inspector.inspect(question)
    print(json.dumps(trace, ensure_ascii=False, indent=2))
    return int(bool(trace["error"]))


if __name__ == "__main__":
    raise SystemExit(main())
