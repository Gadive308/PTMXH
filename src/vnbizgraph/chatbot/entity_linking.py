"""Resolve mentions against a reusable projection of Neo4j names and aliases."""
from dataclasses import dataclass
import re
import unicodedata
from typing import Literal

from rapidfuzz.fuzz import ratio

from .config import Settings
from .database import GraphConnection
from .understanding import Mention


def normalize(text):
    folded = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return " ".join("".join(c for c in folded if not unicodedata.combining(c)).split())


@dataclass(frozen=True)
class Candidate:
    id: str
    name: str
    labels: tuple[str, ...]
    method: str
    matched_name: str
    similarity: float


@dataclass(frozen=True)
class Link:
    mention: Mention
    status: Literal["resolved", "ambiguous", "not_found"]
    candidates: tuple[Candidate, ...]

    @property
    def resolved(self):
        return self.candidates[0] if self.status == "resolved" else None


class EntityLinker:
    def __init__(self, graph: GraphConnection, settings: Settings):
        self.settings = settings
        self.entries = []
        self.name_tokens = {}
        self.known_names = set()
        for row in graph.entity_directory():
            names = dict.fromkeys([row["name"], *(row["aliases"] or [])])
            for name in names:
                if isinstance(name, str) and name.strip():
                    self.entries.append((row["id"], row["name"], tuple(sorted(row["labels"])), name, normalize(name)))
                    self.known_names.add(normalize(name))
                    branch = self.name_tokens
                    for token in re.findall(r"\w+|[^\w\s]", normalize(name)):
                        branch = branch.setdefault(token, {})
                    branch[None] = True

    def qualify_mentions(self, request, question):
        """Expand only model-selected spans contained in a full graph name in the question."""
        if not question or not request.mentions:
            return request
        spans = list(re.finditer(r"\w+|[^\w\s]", question))
        tokens = [normalize(m.group()) for m in spans]
        known = []
        for start in range(len(tokens)):
            branch = self.name_tokens
            for end in range(start, len(tokens)):
                branch = branch.get(tokens[end])
                if branch is None:
                    break
                if None in branch:
                    known.append((start, end + 1))
        mentions = []
        for mention in request.mentions:
            parts = re.findall(r"\w+|[^\w\s]", normalize(mention.text))
            alternatives = set()
            for i in range(len(tokens)):
                if tokens[i:i+len(parts)] != parts:
                    continue
                matches = [(s,e) for s,e in known if s <= i and i+len(parts) <= e]
                for s,e in matches or [(i,i+len(parts))]:
                    if not any(l <= s and e <= r and (l,r) != (s,e) for l,r in matches):
                        alternatives.add(question[spans[s].start():spans[e-1].end()])
            if len(alternatives) != 1:
                return request.model_copy(update={"clarification": "Cần làm rõ tên đầy đủ của thực thể."})
            mentions.append(mention.model_copy(update={"text": alternatives.pop()}))
        return request.model_copy(update={"mentions": mentions})

    def link(self, mention: Mention) -> Link:
        key = normalize(mention.text)
        best = {}
        for eid, canonical, labels, name, normalized in self.entries:
            if mention.label and mention.label not in labels:
                continue
            if mention.text == name:
                tier, method, score = (0, "exact_name", 100) if name == canonical else (1, "exact_alias", 100)
            elif key == normalized:
                tier, method, score = 2, "normalized", 100
            elif len(key) >= 4 and key not in self.known_names:
                tier, method, score = 3, "fuzzy", ratio(key, normalized)
                if score < self.settings.fuzzy_threshold:
                    continue
            else:
                continue
            rank = (tier, -score, name)
            if eid not in best or rank < best[eid][0]:
                best[eid] = (rank, Candidate(eid, canonical, labels, method, name, score))
        if not best:
            return Link(mention, "not_found", ())
        ranked = sorted(best.values(), key=lambda v: (v[0], v[1].id))
        first, _ = ranked[0]
        plausible = tuple(c for rank, c in ranked if rank[0] == first[0]
                          and rank[1] <= first[1] + self.settings.fuzzy_margin)
        return Link(mention, "resolved" if len(plausible) == 1 else "ambiguous", plausible)

    def link_all(self, mentions):
        return tuple(self.link(mention) for mention in mentions)
