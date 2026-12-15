"""Bounded, process-local reference state. Every factual turn requires a new retrieval."""
from collections import OrderedDict, deque
import json
import re
import unicodedata

from .config import DEFAULT_HISTORY_TURNS
from .contracts import ResolvedQuestion, SessionEntity, SessionTurn
from .question_forms import fold, references, unresolved_time
from .understanding import Temporal, relationship_cues, temporal_from_source


class BoundedSessionMemory:
    def __init__(self, max_sessions=64, max_turns=DEFAULT_HISTORY_TURNS):
        if min(max_sessions, max_turns) < 1:
            raise ValueError("Session and history capacities must be positive")
        self.max_sessions, self.max_turns = max_sessions, max_turns
        self.sessions = OrderedDict()

    def recent(self, session_id, *, limit):
        turns = self.sessions.get(session_id)
        return tuple(turns)[-limit:] if turns and limit > 0 else ()

    def append(self, session_id, turn):
        if session_id not in self.sessions:
            if len(self.sessions) == self.max_sessions:
                self.sessions.popitem(last=False)
            self.sessions[session_id] = deque(maxlen=self.max_turns)
        self.sessions.move_to_end(session_id)
        self.sessions[session_id].append(turn)

    def reset(self, session_id):
        self.sessions.pop(session_id, None)


def capture_turn(result):
    request, plan = result.understanding, result.plan
    intent = request.intent if request else None
    if not plan or result.status not in ("success", "empty", "insufficient_temporal_evidence"):
        pending = bool(plan and plan.clarification_kind == "missing_reference")
        return SessionTurn(result.question[:2000] if pending else "", (), (), None, intent)
    anchors = [l.resolved for l in result.links if l.resolved]
    entities = {c.id: SessionEntity(c.id, c.name, c.labels) for c in anchors}
    edges = {}
    coverage = result.answer.coverage
    if result.evidence:
        nodes = {n["id"]: n for n in result.retrieval.nodes}
        for i in coverage.answered_paths:
            path = result.evidence.paths[i]
            if path.graph_uncertain or path.temporal != "supported" or i in coverage.unresolved_subject_paths:
                continue
            edges.update(dict.fromkeys(path.relationship_ids))
            position = 1 if plan.template == "shared_neighbor" else -1
            n = nodes[path.node_ids[position]]
            entities[n["id"]] = SessionEntity(n["id"], n["name"], tuple(n["labels"]))
    bounded = [e for e in entities.values() if len(e.name) <= 256 and len(e.id) <= 256][:12]
    incomplete = (len(bounded) != len(entities) or result.at_row_limit or bool(coverage.uncertain_paths or coverage.unresolved_subject_paths) or
                  bool(result.evidence and len(coverage.answered_paths) < len(result.evidence.paths)))
    return SessionTurn(result.question, tuple(c.id for c in anchors if len(c.id) <= 256),
                       tuple(e for e in edges if len(e) <= 256)[:24], request.temporal, intent,
                       tuple(bounded), tuple(l.mention.text for l in result.links), incomplete,
                       tuple(request.relationship_hints), request.hops, request.aggregation)


def related_history(history, resolved, relationship_types):
    """Only contiguous, complete context for IDs resolved by the existing resolver."""
    if not resolved.bindings or resolved.clarification:
        return ()
    active = {e.id for e in resolved.bindings}
    current = fold(resolved.text)
    roles = relationship_cues(current, relationship_types)
    no_time = Temporal(mode="unspecified")
    scope = temporal_from_source(resolved.text, [e.name for e in resolved.bindings], no_time)
    if scope is None:
        return ()
    rows = []
    for turn in reversed(history):
        entities = [{"name": e.name, "labels": e.labels} for e in turn.entities if e.id in active]
        if turn.incomplete or not turn.question or len(entities) != len(active):
            break
        time = turn.temporal.phrase if turn.temporal else None
        # A new relationship scope needs the resolved name, not old questions about another task.
        if roles != set(turn.relationship_hints) or scope != (turn.temporal or no_time):
            break
        if turn.aggregation != "none" and current != fold(turn.question):
            break
        # Never offer a previous classification or empty draft fields as a new model response.
        data = dict(question=turn.question, entities=entities)
        if turn.relationship_hints:
            data["relations"] = turn.relationship_hints
        if turn.hops:
            data["hops"] = turn.hops
        if turn.aggregation != "none":
            data["aggregation"] = turn.aggregation
        if time:
            data["time"] = time
        row = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        if row not in rows:
            rows.append(row)
    return tuple(reversed(rows))


class SessionResolver:
    def resolve(self, question, history):
        question = unicodedata.normalize("NFC", question).strip()
        if len(question) > 2000:
            return ResolvedQuestion(question)
        turn = history[-1] if history else None
        wording = fold(question)
        refs = references(question)
        follow = re.fullmatch(r"con (.+?) (?:thi sao|thi the nao)[ ?!.]*", wording)
        if not follow and question.casefold().startswith("còn "):
            follow = re.fullmatch(r"con (.+?)[ ?!.]*", wording)
        if turn and turn.intent == "ambiguous" and len(history) >= 2:
            pending = references(turn.question)
            selected = [e for e in history[-2].entities if fold(e.name) == wording.strip(" ?!.")]
            if len(selected) == 1 and len(pending) == 1 and pending[0]["number"] == "singular":
                return ResolvedQuestion(turn.question.replace(pending[0]["text"], selected[0].name, 1),
                                        bindings=tuple(selected))
        if not refs and not follow:
            return ResolvedQuestion(question)

        def unclear(candidates=()):
            names = ", ".join(e.name for e in candidates[:4])
            prompt = f"Bạn muốn hỏi về thực thể nào trong số {names}?" if names else "Bạn muốn hỏi về thực thể hoặc quan hệ nào? Vui lòng nêu tên cụ thể."
            return ResolvedQuestion(question, prompt)

        if not turn or not turn.question:
            return unclear()
        if follow and not refs:
            value = question[follow.start(1):follow.end(1)]
            if re.fullmatch(r"(?:hien nay|hien tai|bay gio|truoc day|trong qua khu|"
                            r"(?:(?:vao|tu|den|truoc|sau) )?(?:nam )?\d{4}(?:\s*(?:den|[-–])\s*(?:nam )?\d{4})?)",
                            fold(value)):
                if turn.temporal and turn.temporal.phrase:
                    if turn.question.count(turn.temporal.phrase) != 1:
                        return unclear()
                    text = turn.question.replace(turn.temporal.phrase, value, 1)
                else:
                    text = turn.question.rstrip(" ?!.") + " " + value + "?"
                return ResolvedQuestion(text, bindings=tuple(e for e in turn.entities if e.id in turn.entity_ids))
            if unresolved_time(fold(value), (), {"mode": "unspecified", "phrase": None}):
                return unclear()
            if len(turn.anchor_mentions) == 1:
                anchor = turn.anchor_mentions[0]
                if turn.question.count(anchor) == 1:
                    return ResolvedQuestion(turn.question.replace(anchor, value, 1), required_mention=value)
            return unclear()
        bound = []
        text = question
        for ref in refs:
            phrase = ref["text"]
            words = fold(phrase).split()
            word = next((w for w in words if w not in {"nhung", "cac", "ca", "hai"}), "")
            label = ("Person" if word in {"ong", "ba", "anh", "chi", "nguoi"} else
                     "Organization" if word in {"cong", "to", "doanh"} else None)
            if word == "ho":
                label = "Person"
            candidates = [e for e in turn.entities if not label or label in e.labels]
            if ref["number"] == "plural":
                if turn.incomplete or len(candidates) != 2:
                    return unclear(candidates)
                text = text.replace(phrase, " và ".join(e.name for e in candidates), 1)
                bound.extend(candidates)
                continue
            if len(candidates) != 1 or turn.incomplete:
                return unclear(candidates)
            entity = candidates[0]
            text = text.replace(phrase, entity.name, 1)
            bound.append(entity)
        return ResolvedQuestion(text, bindings=tuple(bound))
