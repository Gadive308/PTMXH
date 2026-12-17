"""Question-to-retrieval entry point for the local GraphRAG application."""
from dataclasses import dataclass, field
from time import perf_counter
from typing import Literal

from neo4j.exceptions import DriverError, Neo4jError
from requests import RequestException

from .config import Settings
from .answers import HybridAnswerGenerator, INSTRUCTIONS
from .contracts import AnswerContext, EvidenceBundle, GroundedAnswer, ResolvedQuestion
from .context_budget import BoundedContextManager
from .cypher import ControlledCypher, Execution, Retrieval, RetrievalStatus
from .evidence import GraphEvidenceManager
from .database import GraphConnection
from .entity_linking import EntityLinker, Link, normalize
from .models import LanguageModel, ModelAdapter, create_model
from .query_planning import QueryPlan, QueryPlanner
from . import semantic_trace
from .schema import SchemaManager
from .understanding import Interpretation, InterpretationError, QuestionUnderstanding, clarify_reference


Stage = Literal["understanding", "linking", "planning", "compilation", "retrieval", "context"]


@dataclass(frozen=True)
class StageError:
    stage: Stage
    type: str
    cause: str


@dataclass
class GraphRAGResult:
    question: str
    understanding: Interpretation | None = None
    links: tuple[Link, ...] = ()
    plan: QueryPlan | None = None
    execution: Execution | None = None
    error: StageError | None = None
    latency_ms: dict[Stage, float] = field(default_factory=dict)
    evidence: EvidenceBundle | None = None
    context: AnswerContext | None = None
    answer: GroundedAnswer | None = None
    history_available: int = 0
    understanding_history_used: int = 0

    @property
    def retrieval(self) -> Retrieval | None:
        return self.execution.result if self.execution else None

    @property
    def status(self) -> RetrievalStatus | Literal["stage_error"]:
        return self.retrieval.status if self.retrieval else "stage_error"

    @property
    def at_row_limit(self) -> bool:
        """True when additional rows might exist beyond this bounded projection."""
        data = self.retrieval
        if not data or not self.plan or self.plan.template == "aggregate":
            return False
        rows = (len(data.nodes) if self.plan.template == "entity_by_id"
                else len(data.paths) + len(data.uncertain_paths))
        return rows == self.plan.limit


class GraphRAGOrchestrator:
    """Borrows the driver's lifetime. Each call has independent state."""

    def __init__(self, graph: GraphConnection, settings: Settings, *, model: LanguageModel | None = None):
        self.graph = graph
        self.settings = settings
        self.schema = SchemaManager.load()
        linker = EntityLinker(graph, settings)
        self.understanding = QuestionUnderstanding(model if model is not None else create_model(settings), self.schema)
        self.planner = QueryPlanner(linker, self.schema, settings)
        self.compiler = ControlledCypher(self.schema, settings)
        self.evidence_manager = GraphEvidenceManager(graph)
        tokenizer = self.understanding.model.tokenizer if isinstance(self.understanding.model, ModelAdapter) else None
        self.context_manager = BoundedContextManager(settings, tokenizer=tokenizer)

    def answer(self, question: str, *, token_budget: int | None = None, reserved_output_tokens: int | None = None,
               memory: str | tuple[str, ...] = "", resolution: ResolvedQuestion | None = None,
               prefer_deterministic: bool = False) -> GraphRAGResult:
        """Direct callers retain constrained model realization. Chat uses the adaptive policy."""
        result = self.run(question, token_budget=token_budget, reserved_output_tokens=reserved_output_tokens,
                          memory=memory, system_instructions=INSTRUCTIONS, resolution=resolution)
        if (self.settings.snapshot_analytics_answers and result.status == "deferred_analytics"
                and result.plan and result.plan.state == "ready" and result.plan.template == "analytics"
                and not result.plan.entity_ids and result.context.diagnostics.outcome != "insufficient_context_budget"):
            from .analytics import answer_analytics
            result.answer = answer_analytics(result.plan.request)
        else:
            result.answer = HybridAnswerGenerator(self.understanding.model, prefer_deterministic=prefer_deterministic).generate(result)
        if result.answer.method == "fallback":
            semantic_trace.record("answer_fallback", reason=result.answer.validation,
                                  calls=result.answer.answer_model_calls)
        return result

    def run(self, question: str, *, token_budget: int | None = None, reserved_output_tokens: int | None = None,
            memory: str | tuple[str, ...] = "", system_instructions: str = "", resolution: ResolvedQuestion | None = None) -> GraphRAGResult:
        result = GraphRAGResult(question)
        budget = dict(token_budget=token_budget, reserved_output_tokens=reserved_output_tokens,
                      system_instructions=system_instructions)
        if self.context_manager.mandatory_overflow(question, **budget):
            result.error = StageError("context", "InsufficientContextBudget", "mandatory_content_overflow")
            result.context = self.context_manager.prepare(result, memory=memory, **budget)
            return result
        stage: Stage = "understanding"
        started = perf_counter()
        try:
            if resolution and resolution.clarification:
                interpreted = clarify_reference(question, resolution.clarification)
            elif isinstance(memory, tuple) and memory:
                result.history_available = len(memory)
                def prepare(prompt, schema):
                    text, result.understanding_history_used = self.context_manager.understanding_prompt(
                        prompt, memory, token_budget, schema)
                    return text
                interpreted = self.understanding.interpret(question, prepare_prompt=prepare, token_budget=token_budget)
            else:
                interpreted = self.understanding.interpret(question, token_budget=token_budget)
            result.understanding = interpreted
            result.latency_ms[stage] = (perf_counter() - started) * 1000
            stage, started = "linking", perf_counter()
            # Apply full-name qualification once, before binding IDs.
            result.understanding, result.links = self.planner.link_mentions(interpreted, question)
            if resolution:
                bound = {link.resolved.id for link in result.links if link.resolved}
                mentions = {normalize(link.mention.text) for link in result.links}
                missing_name = resolution.required_mention and normalize(resolution.required_mention) not in mentions
                if missing_name or any(e.id not in bound for e in resolution.bindings):
                    result.understanding = clarify_reference(question, "Vui lòng xác nhận tên đầy đủ của thực thể được nhắc tới.")
                    result.links = ()
            result.latency_ms[stage] = (perf_counter() - started) * 1000
            stage, started = "planning", perf_counter()
            result.plan = self.planner.plan_linked(result.understanding, result.links, question)
            result.latency_ms[stage] = (perf_counter() - started) * 1000
            stage, started = "compilation", perf_counter()
            execution = self.compiler.execute_detailed(self.graph, result.plan)
            result.execution = execution
            semantic_trace.record("execution", compiled=bool(execution.compiled), status=result.status)
            result.latency_ms[stage] = execution.compilation_ms
            if execution.retrieval_ms is not None:
                result.latency_ms["retrieval"] = execution.retrieval_ms
        except (ValueError, RequestException, Neo4jError, DriverError, OSError) as exc:
            result.latency_ms[stage] = (perf_counter() - started) * 1000
            cause = exc.__cause__ if isinstance(exc, InterpretationError) else exc
            semantic_trace.failure(stage, exc)
            result.error = StageError(stage, type(exc).__name__, type(cause).__name__)
        result.evidence = self.evidence_manager.bundle(result)
        result.context = self.context_manager.prepare(result, memory=memory, **budget)
        return result
