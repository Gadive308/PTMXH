"""Reusable entry point for conversational GraphRAG over an existing graph connection."""
from dataclasses import asdict, dataclass
from threading import RLock

from .contracts import GraphView, GroundedAnswer
from .config import DEFAULT_HISTORY_TURNS
from .graph_view import RetrievalGraphSerializer
from .session import BoundedSessionMemory, SessionResolver, capture_turn, related_history


@dataclass(frozen=True)
class ChatResponse:
    question: str
    resolved_question: str
    answer: GroundedAnswer
    graph: GraphView

    def to_dict(self):
        return asdict(self)


class ChatbotService:
    def __init__(self, orchestrator, *, max_sessions=64, max_turns=None):
        self.core = orchestrator
        if max_turns is None:
            max_turns = getattr(getattr(orchestrator, "settings", None), "session_history_turns", DEFAULT_HISTORY_TURNS)
        self.memory = BoundedSessionMemory(max_sessions, max_turns)
        self.resolver = SessionResolver()
        self.serializer = RetrievalGraphSerializer()
        # Serialize the local GPU runner and commit each read/resolve/append atomically.
        self._lock = RLock()

    @staticmethod
    def _validate_id(session_id):
        if not isinstance(session_id, str) or not session_id.strip() or len(session_id) > 128:
            raise ValueError("Session ID must contain 1 to 128 characters")

    def ask(self, session_id: str, question: str, *, token_budget: int | None = None) -> ChatResponse:
        self._validate_id(session_id)
        if not isinstance(question, str):
            raise ValueError("Question must be text")
        with self._lock:
            history = self.memory.recent(session_id, limit=self.memory.max_turns)
            resolved = self.resolver.resolve(question, history[-2:])
            memory = related_history(history, resolved, self.core.schema.relationship_types) if resolved.bindings else ()
            result = self.core.answer(resolved.text, resolution=resolved, token_budget=token_budget,
                                      memory=memory, prefer_deterministic=True)
            response = ChatResponse(question, resolved.text, result.answer, self.serializer.project(result))
            self.memory.append(session_id, capture_turn(result))
            return response

    def reset(self, session_id: str):
        self._validate_id(session_id)
        with self._lock:
            self.memory.reset(session_id)
