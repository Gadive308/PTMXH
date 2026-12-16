"""Build bounded, declarative plans. No graph queries are executed here."""
from itertools import permutations
import re
from typing import Literal

from pydantic import Field

from .config import Settings
from . import question_forms as forms, semantic_trace
from .entity_linking import EntityLinker, Link, normalize
from .schema import Pattern, SchemaManager
from .understanding import Fields, Interpretation, QuestionUnderstanding, temporal_from_source


class Step(Fields):
    relationship: str
    stored_source: tuple[str, ...]
    stored_target: tuple[str, ...]
    direction: Literal["incoming", "outgoing", "both"]


class QueryPlan(Fields):
    request: Interpretation
    state: Literal["ready", "clarification", "insufficient_data"]
    reason: str | None = None
    clarification_kind: Literal["entity_not_found", "ambiguous_entity", "missing_reference", "missing_constraints"] | None = None
    template: Literal["entity_by_id", "neighbors", "typed_path", "bounded_path", "shared_neighbor", "aggregate", "analytics"] | None = None
    entity_ids: tuple[str, ...]
    steps: tuple[Step, ...] = ()
    allowed_patterns: tuple[Pattern, ...] = ()
    path_direction: Literal["both"] | None = None
    max_hops: int = Field(ge=0, le=4)
    limit: int = Field(gt=0)
    links: tuple[Link, ...]
    count_target: Literal["node", "source", "target", "relationship", "path"] | None = None
    distinct_endpoints: bool = False


def _count_unit(wording):
    if forms.path_count(wording):
        return "path"
    match = re.search(r"\b(?:bao nhieu|so luong|tong so|dem|so)\s+(?:(?:cac|nhung|tong so)\s+)?"
                      r"(duong (?:di|dan)|(?:moi )?quan he|lien ket|canh)\b", wording)
    if match:
        return "path" if match[1].startswith("duong") else "relationship"
    return None


def _count_target(request, wording, patterns, steps):
    explicit = _count_unit(wording)
    if explicit:
        return explicit
    if not patterns:
        return "node"
    if steps:
        return "source" if steps[-1].direction == "incoming" else "target"
    if set(request.relationship_hints) == {"SUBSIDIARY_OF"}:
        role = forms.ownership_count_role(wording)
        if role:
            return "target" if role == "me" else "source"
    verbs = {"ACQUIRED": "mua lai|thau tom", "FOUNDED": "sang lap|thanh lap", "OWNS": "so huu",
             "APPOINTED": "bo nhiem", "DISMISSED": "mien nhiem"}
    if len(request.relationship_hints) == 1 and (verb := verbs.get(request.relationship_hints[0])):
        role = re.search(r"\b(?:bao nhieu|so luong|tong so|dem|so) (?:cac )?"
                         r"(?:cong t[yi]|doanh nghiep|to chuc|nguoi|doanh nhan) (?:da |tung )?"
                         r"(?:(bi|duoc) )?(?:" + verb + r")\b", wording)
        if role:
            return "target" if role[1] else "source"
    label = request.expected_label
    if label:
        sides = {side for s, _, t in patterns for side, labels in (("source", s), ("target", t))
                 if label in labels}
        return sides.pop() if len(sides) == 1 else None
    # Preserve the structured, unqualified count-of-relationships operation.
    return "relationship" if not wording else None


def _verb_direction(wording, anchor, relationship):
    """Infer voice only for local subject/verb or verb/object constructions."""
    verb = forms.PREDICATES.get(relationship)
    if not verb:
        return None
    noun = r"(?<!\w)" + re.escape(normalize(anchor)) + r"(?!\w)"
    predicate = "(?:" + verb + ")"
    tense = r"(?:duoc ghi nhan )?(?:(?:da|tung|se|dang) )?"
    modifier = {"ACQUIRED_STAKE_IN": r"(?:bo von )?", "MEMBER_COMPANY_OF": r"(?:la )?",
                "LISTED_ON": r"(?:duoc )?"}.get(relationship, "")
    subject = noun + " " + tense
    active = bool(re.search(subject + modifier + predicate + r"\b", wording)
                  or re.search(predicate + r" boi " + noun, wording))
    agent = r"(?:(?:don vi|cong t[yi]|to chuc|doanh nghiep|nguoi) nao |ai )?"
    passive = bool((relationship != "LISTED_ON" and re.search(subject + r"(?:bi|duoc) " + agent + predicate, wording))
                   or re.search(predicate + r" (?:(?:o|tai|vao|tren|cua|khoi) )?" + noun, wording))
    if active != passive:
        return "outgoing" if active else "incoming"
    return None


class QueryPlanner:
    def __init__(self, linker: EntityLinker, schema: SchemaManager, settings: Settings):
        self.linker = linker
        self.schema = schema
        self.settings = settings

    def from_question(self, question: str, understanding: QuestionUnderstanding):
        return self.plan(understanding.interpret(question), question)

    def plan(self, request: Interpretation, question: str = "") -> QueryPlan:
        request, links = self.link_mentions(request, question)
        return self.plan_linked(request, links, question)

    def link_mentions(self, request: Interpretation, question: str) -> tuple[Interpretation, tuple[Link, ...]]:
        request = self.linker.qualify_mentions(request, question)
        return request, self.linker.link_all(request.mentions)

    def plan_linked(self, request: Interpretation, links: tuple[Link, ...], question: str) -> QueryPlan:
        wording = normalize(question)
        ids = tuple(link.resolved.id for link in links if link.resolved)
        labels = [m.label for m in request.mentions] + [request.expected_label]
        maximum = self.settings.max_hops
        limit = min(request.limit or self.settings.max_query_results, self.settings.max_query_results)
        hints = tuple(dict.fromkeys(request.relationship_hints))
        patterns = tuple(p for rel in hints for p in self.schema.patterns_for(rel))

        def result(state, reason=None, template=None, hops=0, steps=(), kind=None):
            count_target = None
            if template == "aggregate" and request.aggregation == "count":
                count_target = _count_target(request, wording, patterns, steps)
                if count_target is None:
                    state, reason, template = "clarification", "Cần xác định đối tượng được đếm và vai trò của nó.", None
            plan = QueryPlan(request=request, state=state, reason=reason, template=template,
                             clarification_kind=(kind or "missing_constraints") if state=="clarification" else None,
                             count_target=count_target,
                             distinct_endpoints=template == "aggregate" and not ids and hints == ("SUBSIDIARY_OF",)
                             and bool(re.search(r"\bcua (?:(?:mot|cac|nhung) )?(?:cong t[yi]|doanh nghiep|to chuc) khac\b", wording)),
                             entity_ids=ids, steps=steps, max_hops=hops, limit=limit, links=links,
                             allowed_patterns=patterns, path_direction="both" if template == "bounded_path" or
                             (count_target == "path" and not steps) else None)
            semantic_trace.planned(plan)
            return plan

        if any(label and not self.schema.has_label(label) for label in labels):
            return result("insufficient_data", "Nhãn yêu cầu không có trong schema.")
        if any(not self.schema.patterns_for(rel) for rel in hints):
            return result("insufficient_data", "Schema thiếu mẫu cho quan hệ yêu cầu.")
        if request.intent == "out_of_scope":
            return result("insufficient_data", "Câu hỏi ngoài phạm vi.")
        if request.context_references:
            return result("clarification", request.clarification or "Vui lòng nêu tên thực thể đang được nhắc đến.",
                          kind="missing_reference")
        for link in links:
            if link.status == "not_found":
                return result("clarification", f"Chưa tìm thấy “{link.mention.text}”. Vui lòng cung cấp tên đầy đủ hoặc bí danh.",
                              kind="entity_not_found")
            if link.status == "ambiguous":
                options = ", ".join(f"{c.name} ({c.id})" for c in link.candidates[:4])
                return result("clarification", f"“{link.mention.text}” khớp nhiều thực thể. Bạn muốn chọn {options}?",
                              kind="ambiguous_entity")
        if request.clarification:
            return result("clarification", request.clarification)
        if question:
            temporal = temporal_from_source(" ".join(question.split()), [m.text for m in request.mentions],
                                            request.temporal)
            if temporal is None:
                return result("clarification", "Vui lòng xác nhận mốc thời gian hoặc khoảng năm cần tra cứu.")
            if temporal != request.temporal:
                request = Interpretation.model_validate({**request.model_dump(), "temporal": temporal})
        if request.limit and request.limit > limit:
            return result("clarification", f"Yêu cầu vượt giới hạn {limit} kết quả.")
        if (request.hops or 0) > maximum or len(hints) > maximum:
            return result("clarification", "Số bước vượt giới hạn cấu hình.")
        if request.intent in ("ranking", "network_metrics", "community", "network_core"):
            return result("ready", template="analytics", hops=maximum if hints else 0)
        if request.intent == "entity_info":
            return result("ready", template="entity_by_id") if ids else result("clarification", "Cần tên thực thể.")
        if request.shared:
            anchor_label = "Organization" if request.shared == "founder" else "Person"
            if len(ids) != 2 or len(set(ids)) != 2 or any(anchor_label not in link.resolved.labels for link in links):
                return result("clarification", "Cần hai thực thể phân biệt có vai trò phù hợp.")
            return result("ready", template="shared_neighbor", hops=2)
        if request.intent == "path_search" or forms.path_count(wording):
            names = [m.text for m in request.mentions]
            operation, depth = forms.path_form(wording, names)
            if request.discover_neighbors:
                depth = forms.discovery_depth(wording, names) if wording else request.hops
            if depth is not None and not 1 <= depth <= maximum:
                return result("clarification", f"Vui lòng chọn độ sâu từ 1 đến {maximum} bước.")
            if request.discover_neighbors and len(ids) == 1 and depth:
                return result("ready", template="bounded_path", hops=depth)
            if re.search(r"\b(?:co huong|mot chieu|theo chieu|dung \d+|chinh xac|khong lap|ngan nhat|chi qua|bat buoc|gian tiep)\b", wording):
                return result("insufficient_data", "Chưa hỗ trợ ràng buộc chiều, độ dài chính xác hoặc lọc đường đi này.")
            if len(set(ids)) != 2 or len(ids) != 2:
                return result("clarification", "Cần hai đầu đường đi phân biệt.")
            if forms.path_count(wording):
                if not depth:
                    return result("clarification", f"Bạn muốn đếm đường đi trong tối đa bao nhiêu bước (1–{maximum})?")
                if (hints or operation != "count" or request.intent != "aggregation"
                        or request.aggregation != "count" or request.hops not in (None, depth)):
                    return result("insufficient_data", "Chỉ hỗ trợ đếm đường giữa hai tên với số bước tối đa, đi hai chiều.")
                request = request.model_copy(update={"hops": depth})
                return result("ready", template="aggregate", hops=depth)
            if depth and request.hops not in (None, depth):
                return result("clarification", "Cần xác nhận giới hạn số bước.")
            if wording and (operation != "connect" or hints or request.aggregation != "none"):
                return result("clarification", "Bạn muốn kiểm tra một quan hệ cụ thể hay tìm đường giữa hai thực thể?")
            return result("ready", template="bounded_path", hops=depth or request.hops or maximum)
        if request.intent == "aggregation" and not hints:
            if _count_unit(wording) == "relationship":
                return result("ready", template="aggregate", hops=1)
            return result("ready", template="aggregate", hops=(request.hops or maximum) if ids else 0)
        if request.intent == "aggregation" and not ids and len(hints) == 1:
            if hints == ("SUBSIDIARY_OF",) and forms.names_company_owner(wording):
                return result("clarification", "Bạn muốn đếm cho doanh nghiệp nào? Vui lòng cho biết tên.")
            return result("ready", template="aggregate", hops=1)
        if not ids or not hints:
            return result("clarification", "Cần thực thể xuất phát và loại quan hệ.")
        if request.intent == "direct_relationship" and len(hints) > 1:
            return result("clarification", "Cần phân biệt quan hệ song song với chuỗi nhiều bước.")
        chain = forms.company_chain(wording, [m.text for m in request.mentions], hints)
        rest = tuple(rel for rel in hints if rel not in {kind for kind, _ in chain})
        if len(chain) > 1 and len(chain) + len(rest) != request.hops:
            return result("clarification", "Cần xác định số bước trong chuỗi công ty.")
        if request.intent == "multi_hop" and len(hints) < 2 and len(chain) < 2:
            return result("clarification", "Chưa đủ thông tin để xác định các bước quan hệ.")
        if len(ids) > 2:
            return result("clarification", "Cần xác định vai trò của từng thực thể.")
        target = links[1].resolved.labels if len(ids) == 2 else ()
        paths = []
        company = r"(?:cong t[yi]|doanh nghiep|to chuc)"
        parent = bool(re.search(r"\b" + company + r" me cua\b", wording))
        child = bool(re.search(r"\b" + company + r" con cua\b", wording))
        anchor_is_role = bool(re.search(re.escape(normalize(request.mentions[0].text))
                                        + r" (?:co phai )?la " + company + r" (?:me|con) cua\b", wording))
        directions = {rel: _verb_direction(wording, request.mentions[0].text, rel) for rel in hints}
        orders = permutations(hints)
        if chain:
            # The innermost company is adjacent to the named anchor.
            orders = (tuple(kind for kind, _ in chain) + tail for tail in permutations(rest))
        for order in orders:
            partial = [(links[0].resolved.labels, ())]
            for index, rel in enumerate(order):
                following = []
                required = directions[rel] if index == 0 else None
                if index < len(chain):
                    required = chain[index][1]
                elif rel == "SUBSIDIARY_OF" and parent != child:
                    required = "outgoing" if parent != anchor_is_role else "incoming"
                for source, _, dest in self.schema.patterns_for(rel):
                    options = (("outgoing", source, dest), ("incoming", dest, source))
                    if rel == "CODESHARES_WITH" and source == dest:
                        options = (("both", source, dest),)
                    for direction, start, end in options:
                        if required and direction != required:
                            continue
                        for current, steps in partial:
                            if set(start) == set(current):
                                step = Step(relationship=rel, stored_source=source, stored_target=dest, direction=direction)
                                following.append((end, (*steps, step)))
                partial = following
            paths.extend(steps for end, steps in partial if (not target or set(target) == set(end))
                         and (not request.expected_label or request.expected_label in end))
        if not paths:
            return result("insufficient_data", "Không có mẫu schema phù hợp hai đầu quan hệ.")
        if len(paths) != 1:
            return result("clarification", "Có nhiều chiều hoặc chuỗi quan hệ phù hợp. Cần làm rõ hướng truy vấn.")
        template = "aggregate" if request.intent == "aggregation" else "neighbors" if len(paths[0]) == 1 else "typed_path"
        return result("ready", template=template, hops=len(paths[0]), steps=paths[0])
