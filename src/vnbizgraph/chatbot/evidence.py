"""Bounded lookup, validation and presentation of graph-linked Wikipedia observations."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
import json
import re
from time import perf_counter
from typing import TYPE_CHECKING
from urllib.parse import parse_qs, urlsplit

from neo4j.exceptions import DriverError, Neo4jError

from .contracts import (EdgeEvidence, EvidenceBundle, EvidenceIssue, EvidenceItem, EvidenceReference, PathEvidence,
                        Provenance, TemporalAssessment)
from .entity_linking import normalize
from .temporal_evidence import ObservationTime, conflicting_dates
if TYPE_CHECKING:
    from .orchestrator import GraphRAGResult


MAX_EDGES = 32
MAX_REFERENCES = 64
MAX_SELECTED = 12


@dataclass
class _Candidate:
    item: EvidenceItem
    assessment: TemporalAssessment
    score: tuple[int, ...]
    extra_ids: int
    extra_records: int


def _terms(text):
    return set(re.findall(r"\w+", normalize(text)))


def _record(record, edge):
    """Reject contradictory provenance. Retain usable excerpts with explicit provenance gaps."""
    raw, text = record.get("raw_excerpt"), record.get("text")
    attrs = record.get("attributes", {})
    if not all(isinstance(s, str) and s.strip() for s in (raw, text)) or not isinstance(attrs, dict):
        raise ValueError("invalid excerpt, text or attributes")
    for key in ("term_text", "as_of_revision_timestamp", "temporal_status"):
        if attrs.get(key) is not None and not isinstance(attrs[key], str):
            raise ValueError("invalid " + key)
    fields = {key: record.get(key) for key in ("page_id", "language", "title", "url", "revision_id",
                                               "revision_url", "retrieved_at", "locator", "method")}
    fields["revision_timestamp"] = attrs.get("as_of_revision_timestamp")
    for key, value in fields.items():
        if value is None:
            continue
        if key in ("revision_id", "page_id"):
            if type(value) is not int or value <= 0:
                raise ValueError("invalid " + key)
        elif not isinstance(value, str):
            raise ValueError("invalid " + key)
        elif not value.strip():
            fields[key] = None
        elif key in ("retrieved_at", "revision_timestamp"):
            if datetime.fromisoformat(value).utcoffset() is None:
                raise ValueError("timestamp lacks UTC offset")
    p = Provenance(**fields)
    for value in (p.url, p.revision_url):
        if value:
            url = urlsplit(value)
            if url.scheme != "https" or not url.hostname or not url.hostname.endswith(".wikipedia.org"):
                raise ValueError("invalid Wikipedia URL")
            if p.language and url.hostname != f"{p.language}.wikipedia.org":
                raise LookupError("language and URL disagree")
    if p.revision_id and p.revision_url and parse_qs(urlsplit(p.revision_url).query).get("oldid") != [str(p.revision_id)]:
        raise LookupError("revision URL and ID disagree")
    gaps = [key for key in fields if key != "revision_timestamp" and not fields[key]]
    return EvidenceItem(record["id"], edge["id"], p.revision_url or p.url or "", raw, text, p, attrs,
                        edge.get("review_status")), gaps


def _read_edge(edge, row, constraint, clock, terms, issues):
    eid = edge["id"]

    def issue(kind, detail, ref=None):
        issues.append(EvidenceIssue(eid, ref, kind, detail))

    ids = edge.get("evidence_ids") or []
    if not isinstance(ids, list) or any(not isinstance(i, str) or not i for i in ids[:MAX_REFERENCES]):
        issue("malformed", "invalid evidence ID list")
        return []
    if not ids:
        issue("missing", "edge has no evidence IDs")
        return []
    if len(ids) > MAX_REFERENCES:
        issue("limit", "edge exceeds reference cap; all IDs retained in graph retrieval")
        return []
    if not row or any(row[key] != edge[key] for key in ("source", "type", "target")):
        issue("inconsistent", "edge binding absent, ambiguous or changed")
        return []
    if row["oversized"]:
        issue("limit", "embedded evidence exceeds character cap")
        return []
    if row["records"] is None:
        for ref in ids[:MAX_REFERENCES]:
            issue("missing", "edge has no embedded records", ref)
        return []
    try:
        records = json.loads(row["records"])
        if not isinstance(records, list):
            raise ValueError()
    except (TypeError, ValueError, RecursionError):
        issue("malformed", "invalid embedded JSON array")
        return []
    if len(records) > MAX_REFERENCES:
        issue("limit", "edge exceeds record cap; original references retained in graph retrieval")
        return []
    expected = set(ids)
    by_id = {}
    occurrences = Counter()
    requested = Counter(ids)
    corrupt = set()
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("id"), str) or not record["id"]:
            issue("malformed", "embedded record lacks a string ID")
            continue
        ref = record["id"]
        if ref not in expected:
            issue("inconsistent", "embedded record absent from edge ID list", ref)
        elif ref in by_id and by_id[ref] != record:
            corrupt.add(ref)
            issue("inconsistent", "different payloads under one ID", ref)
        else:
            occurrences[ref] += 1
            by_id[ref] = record
    candidates = []
    for ref in sorted(expected - corrupt):
        if ref not in by_id:
            issue("missing", "ID absent from embedded records", ref)
            continue
        try:
            item, gaps = _record(by_id[ref], edge)
        except (ValueError, LookupError) as exc:
            issue("inconsistent" if isinstance(exc, LookupError) else "malformed", str(exc), ref)
            continue
        if gaps:
            issue("incomplete_provenance", ", ".join(gaps), ref)
        assessment = clock.evaluate(constraint, item, edge)
        if assessment.reason == "invalid_or_conflicting_event_year":
            issue("temporal_conflict", assessment.reason, ref)
        score = ({"supported": 2, "uncertain": 1, "excluded": 0}[assessment.verdict], -len(gaps),
                 len(terms & _terms(item.text)), int(bool(item.provenance.locator)))
        candidates.append(_Candidate(item, assessment, score, requested[ref] - 1, occurrences[ref] - 1))
    return candidates


def _rank(groups, order, limit):
    """One record per article per edge. Round-robin across edges before a second source."""
    queues, refs, selected = {}, [], []
    for eid in order:
        candidates = groups.get(eid, ())
        articles, seen = {}, {}
        queue = queues[eid] = []
        for c in sorted(candidates, key=lambda x: (tuple(-n for n in x.score), x.item.evidence_id)):
            item, p = c.item, c.item.provenance
            key = (p.language, p.page_id) if p.language and p.page_id else (p.url or "unknown_article",)
            content = (p, item.excerpt, item.text, json.dumps(item.attributes, sort_keys=True))
            if content in seen:
                refs.append(_reference(c, "duplicate", seen[content]))
            elif key in articles:
                refs.append(_reference(c, "same_article", articles[key]))
            else:
                articles[key] = item.evidence_id
                queue.append(c)
            seen.setdefault(content, item.evidence_id)
    for i in range(max(map(len, queues.values()), default=0)):
        for queue in queues.values():
            if i >= len(queue):
                continue
            c = queue[i]
            if len(selected) < limit:
                selected.append(c.item)
                refs.append(_reference(c, "selected", None))
            else:
                refs.append(_reference(c, "selection_limit", None))
    return tuple(selected), tuple(refs)


def _reference(c, disposition, representative):
    return EvidenceReference(c.item.evidence_id, c.item.relationship_id, c.item.provenance, c.assessment,
                             c.item.review_status, c.score, disposition, representative, c.extra_ids, c.extra_records)


def _quarantine_shared_ids(groups, issues):
    # The extractor's observation ID includes the source, relationship type and target.
    counts = Counter(c.item.evidence_id for candidates in groups.values() for c in candidates)
    withheld = []
    for eid, candidates in groups.items():
        eligible = []
        for c in candidates:
            if counts[c.item.evidence_id] == 1:
                eligible.append(c)
            else:
                issues.append(EvidenceIssue(eid, c.item.evidence_id, "inconsistent", "ID bound to multiple edges"))
                withheld.append(_reference(c, "inconsistent_binding", None))
        groups[eid] = eligible
    return tuple(withheld)


def _edge_order(paths, edges, unavailable=()):
    """Keep complete short paths together when lookup or presentation slots are scarce."""
    ordered = sorted(paths, key=lambda p: (any(eid in unavailable for eid in p[1]), p[2], len(p[1]), tuple(p[1])))
    ids = dict.fromkeys(eid for _, rels, _ in ordered for eid in rels if eid in edges)
    return list(ids) + sorted(edges.keys() - ids.keys())


class GraphEvidenceManager:
    def __init__(self, graph):
        self.graph = graph

    def select(self, result: "GraphRAGResult", *, limit: int) -> tuple[EvidenceItem, ...]:
        return self.bundle(result, limit=limit).selected

    def bundle(self, result: "GraphRAGResult", *, limit: int = MAX_SELECTED) -> EvidenceBundle:
        started = perf_counter()
        clock = ObservationTime()
        data = result.retrieval
        edges, paths = {}, []
        if data:
            edges.update((e["id"], e) for e in data.relationships)
            paths.extend((p["nodes"], p["relationships"], False) for p in data.paths)
            for p in data.uncertain_paths:
                edges.update((e["id"], e) for e in p["relationships"])
                paths.append(([n["id"] for n in p["nodes"]], [e["id"] for e in p["relationships"]], True))
        issues, limitations = [], []
        groups = {}
        ids = _edge_order(paths, edges)
        bindings = [{"id": eid, "source": edges[eid]["source"]} for eid in ids[:MAX_EDGES]]
        if len(ids) > MAX_EDGES:
            limitations.append("edge_lookup_limit")
        if result.at_row_limit:
            limitations.append("graph_row_limit")
        rows = defaultdict(list)
        if bindings:
            try:
                for row in self.graph.relationship_evidence(bindings):
                    rows[row["id"]].append(row)
            except (Neo4jError, DriverError, OSError):
                issues.extend(EvidenceIssue(b["id"], None, "lookup_error", "evidence read failed") for b in bindings)
            else:
                terms = _terms(result.question)
                for eid in ids[:MAX_EDGES]:
                    matches = rows[eid]
                    groups[eid] = _read_edge(edges[eid], matches[0] if len(matches) == 1 else None,
                                             result.understanding.temporal, clock, terms, issues)
        for eid in ids[MAX_EDGES:]:
            issues.append(EvidenceIssue(eid, None, "limit", "edge outside lookup budget"))
        withheld = _quarantine_shared_ids(groups, issues)
        structural_issues = {i.relationship_id for i in issues if i.kind != "temporal_conflict"}
        conflicts = {i.relationship_id for i in issues if i.kind == "temporal_conflict"}
        for eid, candidates in groups.items():
            if conflicting_dates(c.item for c in candidates):
                issues.append(EvidenceIssue(eid, None, "temporal_conflict", "observations disagree on time"))
                conflicts.add(eid)
        unavailable = structural_issues | conflicts | {eid for eid in ids if not any(
            c.assessment.verdict == "supported" for c in groups.get(eid, ()))}
        selected, refs = _rank(groups, _edge_order(paths, edges, unavailable), max(0, min(limit, MAX_SELECTED)))
        refs += withheld
        if any(r.disposition == "selection_limit" for r in refs):
            limitations.append("presentation_limit")
        associations = []
        attempted = {binding["id"] for binding in bindings}
        for eid in ids:
            edge = edges[eid]
            listed = edge.get("evidence_ids") or []
            bound = MAX_REFERENCES if eid in attempted else 0
            resolved = {c.item.evidence_id for c in groups.get(eid, ())}
            if not isinstance(listed, list):
                listed = []
            unresolved = tuple(i for i in listed[:bound] if isinstance(i, str) and i not in resolved)
            associations.append(EdgeEvidence(eid, edge["source"], edge["target"], edge["type"], edge.get("review_status"),
                                             unresolved, max(0, len(listed) - bound)))
        presented = {item.relationship_id for item in selected}
        coverage = []
        for nodes, rels, uncertain in paths:
            complete = all(groups.get(eid) and eid not in structural_issues for eid in rels)
            states = [{c.assessment.verdict for c in groups.get(eid, ())} for eid in rels]
            temporal = "uncertain"
            if complete and not conflicts.intersection(rels):
                if any(v == {"excluded"} for v in states):
                    temporal = "excluded"
                elif all("supported" in v for v in states):
                    temporal = "supported"
            coverage.append(PathEvidence(tuple(nodes), tuple(rels), uncertain, bool(complete), temporal,
                                         all(eid in presented for eid in rels)))
        if edges:
            state = ("partial" if structural_issues else "available") if any(groups.values()) else "unavailable"
        else:
            state = "empty" if result.status == "empty" else "not_applicable"
        return EvidenceBundle(result.status, state, clock.evaluated_at, selected, refs, tuple(associations),
                              tuple(issues), tuple(coverage),
                              tuple(limitations), (perf_counter() - started) * 1000)
