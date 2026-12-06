"""Evaluate the time expressed by one observation at calendar-year precision."""
import re
from datetime import datetime, timezone

from .contracts import EvidenceItem, TemporalAssessment
from .cypher import EdgeRecord, OCCURRENCE_TYPES, asks_past_occurrence
from .entity_linking import normalize
from .understanding import Temporal


TERM = re.compile(r"(\d{4})\s*[-–—]\s*(\d{4}|present)", re.I)


def conflicting_dates(items):
    """Multiple tenures can coexist. Two closed ends for the same start require review."""
    years = set()
    terms = {}
    for item in items:
        attrs = item.attributes
        if attrs.get("event_year") is not None:
            years.add(str(attrs["event_year"]))
        term = TERM.fullmatch(str(attrs.get("term_text", "")))
        if term and term[2].isdigit() and terms.setdefault(term[1], term[2]) != term[2]:
            return True
    return len(years) > 1


def _year_window(constraint: Temporal) -> tuple[int, int] | None:
    year = r"(?:nam\s+)?(\d{4})"
    formats = {"range": rf"(?:tu\s+)?{year}\s*(?:den|[-–])\s*{year}",
               "before": rf"truoc\s+{year}", "after": rf"sau\s+{year}",
               "since": rf"tu\s+{year}", "until": rf"den\s+{year}",
               "as_of": rf"(?:(?:vao|tai)\s+)?{year}"}
    match = re.fullmatch(formats[constraint.mode], normalize(constraint.phrase or ""))
    if not match:
        return None
    y = int(match[1])
    if constraint.mode == "range":
        return (y, int(match[2])) if y <= int(match[2]) else None
    return {"as_of": (y, y), "before": (0, y-1), "after": (y+1, 9999),
            "since": (y, 9999), "until": (0, y)}[constraint.mode]


class ObservationTime:
    def __init__(self, evaluated_at: datetime | None = None):
        self.evaluated_at = evaluated_at or datetime.now(timezone.utc)

    def evaluate(self, constraint: Temporal, evidence: EvidenceItem, edge: EdgeRecord) -> TemporalAssessment:
        def verdict(state, reason):
            return TemporalAssessment(evidence.evidence_id, evidence.relationship_id, state, reason)

        attrs = evidence.attributes
        event = attrs.get("event_year")
        edge_year = edge.get("event_year")
        if event is not None and (not re.fullmatch(r"[0-9]{4}", str(event)) or
                                  (edge_year is not None and str(edge_year) != str(event))):
            return verdict("uncertain", "invalid_or_conflicting_event_year")
        mode = constraint.mode
        status = attrs.get("temporal_status")
        if mode == "unspecified":
            return verdict("supported", "no_temporal_constraint")
        if mode == "current":
            return verdict("uncertain", "no_verified_present_validity")
        term = TERM.fullmatch(str(attrs.get("term_text", "")))
        first = last = None
        open_term = False
        if event is not None:
            first = last = int(event)
        elif term:
            first = int(term[1])
            open_term = term[2].lower() == "present"
            last = first if open_term else int(term[2])
            if last < first:
                return verdict("uncertain", "invalid_term")
        if mode == "historical":
            if status == "historical" or (first is not None and first < self.evaluated_at.year):
                return verdict("supported", "historical_observation_or_dated_occurrence")
            if (first is None and edge_year is None and edge.get("type") in OCCURRENCE_TYPES
                    and asks_past_occurrence(constraint)):
                return verdict("supported", "recorded_event_without_requested_date")
            return verdict("uncertain", "no_historical_date_or_marker")
        window = _year_window(constraint)
        if window is None or first is None:
            return verdict("uncertain", "no_applicable_year_or_term")
        if first <= window[1] and last >= window[0]:
            return verdict("supported", "event_in_window" if event is not None else "reported_term_overlaps_window")
        if open_term and window[0] > first:
            return verdict("uncertain", "open_term_end_unknown")
        return verdict("excluded", "observation_outside_window")
