"""Opt-in per-context semantic diagnostics. Never record free text, IDs or prompts."""
from contextlib import contextmanager
from contextvars import ContextVar
import re

from pydantic import ValidationError


_current = ContextVar("semantic_trace", default=None)


@contextmanager
def capture_semantics():
    events = []
    token = _current.set(events)
    try:
        yield events
    finally:
        _current.reset(token)


def record(stage, **fields):
    events = _current.get()
    if events is not None:
        events.append({"stage": stage, **fields})


def interpretation(stage, values):
    events = _current.get()
    if events is None:
        return
    fields = {k: values[k] for k in (
        "intent", "expected_label", "relationship_hints", "analytics", "aggregation", "ranking",
        "limit", "hops", "analytics_scope", "projection", "degree_definition", "shared",
        "asks_existence", "discover_neighbors") if k in values}
    fields.update(mention_labels=[m.get("label") for m in values["mentions"]],
                  temporal=values["temporal"]["mode"],
                  years=re.findall(r"\b\d{4}\b", values["temporal"].get("phrase") or ""),
                  clarification=bool(values.get("clarification")))
    previous = next((e["fields"] for e in reversed(events) if "fields" in e), {})
    changes = [] if stage == "draft" else [k for k in fields if fields[k] != previous.get(k)]
    record(stage, fields=fields, changed=changes)


def failure(stage, error):
    if _current.get() is None:
        return
    locations = []
    if isinstance(error, ValidationError):
        for item in error.errors(include_input=False, include_context=False, include_url=False):
            # Extra keys and validator messages can themselves contain sensitive input.
            loc = [] if item["type"] == "extra_forbidden" else list(item["loc"])
            locations.append(dict(path=loc, validation=item["type"]))
    record(stage, error=type(error).__name__, locations=locations)


def planned(plan):
    if _current.get() is None:
        return
    interpretation("effective_request", plan.request.model_dump())
    if plan.template == "analytics" and len(plan.request.analytics) == 1:
        from .understanding import snapshot_scope
        scope, projection = snapshot_scope(plan.request.analytics[0])
        record("snapshot_contract", scope=scope, projection=projection)
    record("plan", **plan.model_dump(mode="json", include={
        "state", "template", "clarification_kind", "steps", "max_hops", "path_direction",
        "count_target", "distinct_endpoints", "limit"}), endpoints=len(plan.entity_ids))
