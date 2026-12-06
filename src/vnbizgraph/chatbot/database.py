from neo4j import GraphDatabase, Query, READ_ACCESS
from neo4j.exceptions import DriverError, Neo4jError

from .config import Settings


class GraphConnection:
    """Own one reusable driver. Each predefined read opens a short-lived session."""

    def __init__(self, settings: Settings):
        self.settings = settings
        password = settings.neo4j_password.get_secret_value()
        self._driver = GraphDatabase.driver(
            settings.neo4j_uri, auth=(settings.neo4j_user, password) if password else None,
            connection_timeout=settings.query_timeout_seconds,
            connection_acquisition_timeout=settings.query_timeout_seconds,
            max_transaction_retry_time=0,
        )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()

    def close(self):
        self._driver.close()

    def _read(self, statement, parameters):
        with self._driver.session(database=self.settings.neo4j_database, default_access_mode=READ_ACCESS) as session:
            return session.run(Query(statement, timeout=self.settings.query_timeout_seconds), parameters).data()

    def health_check(self) -> bool:
        try:
            return self._read("RETURN 1 AS ok", {}) == [{"ok": 1}]
        except (DriverError, Neo4jError):
            return False

    def relationship_evidence(self, bindings: list[dict]):
        """Read only bounded embedded records anchored at the stored source node."""
        if len(bindings) > 32:
            raise ValueError("Too many evidence bindings")
        return self._read(
            "UNWIND $bindings AS b MATCH (s:VNBusinessEntity {id:b.source})-[r]->(t:VNBusinessEntity) "
            "WHERE r.id=b.id AND r.dataset='vnbizgraph' "
            "RETURN r.id AS id, s.id AS source, t.id AS target, type(r) AS type, "
            "size(r.evidence_json) > $chars AS oversized, "
            "CASE WHEN size(r.evidence_json) <= $chars THEN r.evidence_json END AS records "
            "LIMIT $row_limit",
            {"bindings": bindings, "chars": 131072, "row_limit": len(bindings) + 1})

    def entities_named(self, name: str) -> list[dict]:
        return self._read(
            "MATCH (n:VNBusinessEntity {name: $name}) RETURN n.id AS id, n.name AS name "
            "ORDER BY n.id LIMIT $limit",
            {"name": name, "limit": self.settings.max_query_results},
        )

    def schema_metadata(self) -> dict:
        """Read export-compatible metadata without returning entities or evidence."""
        statements = {
            "node_labels": "CALL db.labels() YIELD label RETURN label",
            "relationship_types": "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType",
            "node_properties": "CALL db.schema.nodeTypeProperties()",
            "relationship_properties": "CALL db.schema.relTypeProperties()",
            "node_counts": "MATCH (n) RETURN labels(n) AS labels, count(*) AS count",
            "relationship_patterns": (
                "MATCH (s)-[r]->(t) RETURN labels(s) AS source_labels, type(r) AS relationship, "
                "labels(t) AS target_labels, count(*) AS count"
            ),
        }
        with self._driver.session(database=self.settings.neo4j_database, default_access_mode=READ_ACCESS) as session:
            with session.begin_transaction(timeout=self.settings.query_timeout_seconds) as tx:
                return {key: tx.run(statement).data() for key, statement in statements.items()}

    def entity_directory(self):
        return self._read(
            "MATCH (n:VNBusinessEntity) WHERE n.id IS NOT NULL AND n.name IS NOT NULL "
            "RETURN n.id AS id, n.name AS name, labels(n) AS labels, coalesce(n.aliases, []) AS aliases", {})

    def entity_by_id(self, entity_id: str):
        return self._read("MATCH (n:VNBusinessEntity {id: $id}) RETURN n.id AS id, n.name AS name, "
                          "labels(n) AS labels LIMIT 1", {"id": entity_id})
