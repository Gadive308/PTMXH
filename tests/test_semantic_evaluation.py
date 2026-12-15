"""Deterministic evaluator checks. No Ollama requests or graph connection."""
from dataclasses import replace
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import evaluate_semantic_understanding as runner
from scripts.semantic_reference import path_pattern
from scripts.semantic_scoring import (FAIL, NA, PASS, UNKNOWN, canonical_step, observe, score,
                                      semantic_checks, targeted)
from test_chatbot_answers import generate
from test_chatbot_context import relation_result
from test_chatbot_evidence import record
from test_chatbot_orchestrator import draft
from vnbizgraph.chatbot.config import Settings
from vnbizgraph.chatbot.answers import _STATES
from vnbizgraph.chatbot.contracts import GroundedAnswer
from vnbizgraph.chatbot.cypher import Execution, Retrieval
from vnbizgraph.chatbot.orchestrator import GraphRAGResult
from vnbizgraph.chatbot.service import ChatbotService
from vnbizgraph.chatbot.understanding import Interpretation


@pytest.fixture(scope="module")
def cases():
    _, rows=runner.load_split(runner.FIXTURES/"semantic_development.json",runner.FIXTURES/"semantic_manifest.json")
    return {r["id"]:r for r in rows}


def test_membership_and_tamper(cases,tmp_path):
    assert len(cases)==48
    p=tmp_path/"fixture.json"
    p.write_text("{}",encoding="utf-8")
    with pytest.raises(ValueError,match="digest"):
        runner.load_split(p,runner.FIXTURES/"semantic_manifest.json")


def test_repeated_role_and_empty_trace(cases):
    c=cases["SD030"]
    checks,counts=semantic_checks(c,{})
    assert checks["relations"]==checks["ordered_plan"]==UNKNOWN and counts is None
    s=c["semantic"]
    step=("SUBSIDIARY_OF","outgoing","Organization")
    obs=dict(intent="multi_hop",relations=["SUBSIDIARY_OF"],steps=[step],hops=1,target_label="Organization",
             bindings=[("anchor",s["bindings"][0]["id"])],missed=[],aggregation="none",count_target=None,
             temporal_mode="unspecified",years=[])
    checks,counts=semantic_checks(c,obs)
    assert counts=={"tp":1,"fp":0,"fn":1}
    assert checks["ordered_plan"]==checks["direction"]==FAIL


def test_symmetric_semantics_and_strict_reference_pattern(cases):
    for way in ("incoming","outgoing","both"):
        assert canonical_step("CODESHARES_WITH",way,"Organization")==("CODESHARES_WITH","symmetric","Organization")
    assert canonical_step("OWNS","incoming","Organization")!=canonical_step("OWNS","outgoing","Organization")
    assert "-[:CODESHARES_WITH]-" in path_pattern(cases["SD033"]["semantic"]["steps"])
    with pytest.raises(ValueError):
        path_pattern([{"relationship":"OWNS","direction":"both","target_label":"Organization"}])


@pytest.mark.parametrize("cid,text,ok",[
    ("SD045","Bạn muốn hỏi về công ty mẹ hay cá nhân điều hành?",True),
    ("SD046","Bạn muốn hỏi về CEO hay chủ tịch HĐQT?",True),
    ("SD045","Bạn có thể làm rõ thực thể hoặc quan hệ không?",False),
    ("SD046","Bạn muốn biết CEO nào?",False)])
def test_clarification(cases,cid,text,ok):
    assert targeted(text,cases[cid]["expected"]["clarification_concepts"]) is ok


def test_session_uses_raw_turns_and_resets(cases,monkeypatch):
    c=cases["SD041"]
    b=c["semantic"]["bindings"][0]
    graph,model=Mock(),Mock()
    node=dict(id=b["id"],name="VinES",labels=["Organization","VNBusinessEntity"])
    graph.entity_directory.return_value=[dict(node,aliases=[])]
    graph.relationship_evidence.return_value=[]
    graph._read.side_effect=[[{"nodes":[node]}],[]]
    model.generate_json.side_effect=[draft("entity_info",["VinES"]),draft("direct_relationship",["VinES"],["MERGED_INTO"],1)]
    app=runner.TracedCore(graph,Settings(),model=model)
    service=ChatbotService(app)
    monkeypatch.setattr(runner,"checked_reference",lambda db,case:[])
    row=runner.evaluate_case(service,c,graph,"isolated")
    assert [t["question"] for t in row["turns"]]==[*c["prefix_questions"],c["question"]]
    assert row["prefix_ok"] and "VinES" in row["turns"][1]["resolved_question"]
    assert not service.memory.recent("isolated",limit=2)
    assert row["checks"]["end_to_end"]==FAIL
    assert row["model_calls"] is None and row["input_tokens"] is None


def test_evidence_and_stored_direction_are_independent(cases):
    r=relation_result(hops=1)
    r.answer=generate(r)
    data=r.retrieval
    edge=data.relationships[0]
    role=edge["type"]
    label="Organization"
    r.understanding=Interpretation(**draft("direct_relationship",[],[role],1))
    r.plan.steps=[SimpleNamespace(relationship=role,direction="incoming",stored_target=(label,),stored_source=(label,))]
    r.plan.count_target=None
    rows=[dict(nodes=data.nodes,edges=[dict(edge)],uncertain=False)]
    db=Mock()
    original=record("E0")
    cite=r.answer.citations[0].reference
    for k in ("page_id","revision_id","title","revision_url","url","locator","method"):
        original[k]=getattr(cite.provenance,k)
    db._read.return_value=[{"id":edge["id"],"records":json.dumps([original])}]
    c=dict(cases["SD016"],expected={"retrieval":"success","answer":"success"},
           semantic=dict(cases["SD016"]["semantic"],bindings=[],steps=[dict(relationship=role,direction="incoming",target_label=label)]),
           reference=dict(paths=[dict(data.paths[0],uncertain=False)],count=None))
    good=score(c,r,db,rows)["checks"]
    assert good["grounded_answer"]==good["retrieval_exact"]==PASS
    original_answer=r.answer
    extra="VinFast là công ty con của Apple."
    r.answer=replace(original_answer, text=original_answer.text+" "+extra,
                     qualifications=(*original_answer.qualifications,extra))
    changed=score(c,r,db,rows)["checks"]
    assert changed["retrieval_exact"]==PASS
    assert changed["unsupported_claims"]==changed["grounded_answer"]==FAIL
    r.answer=original_answer
    edge["source"],edge["target"]=edge["target"],edge["source"]
    assert score(c,r,db,rows)["checks"]["retrieval_exact"]==FAIL
    r.answer=replace(r.answer,text=r.answer.text+" Một khẳng định thêm.")
    bad=score(c,r,db,rows)
    assert bad["checks"]["unsupported_claims"]==UNKNOWN and bad["review"]


def test_non_applicable_and_missing_metrics():
    rows=[dict(outcome="infrastructure_failure",checks=dict.fromkeys(runner.METRICS,UNKNOWN)),
          dict(outcome="success",checks=dict.fromkeys(runner.METRICS,NA))]
    metrics=runner.summarize(rows)
    assert metrics["intent"]["rate"] is None and metrics["model_calls"]["observed"]==0
    assert metrics["relation_micro"]["f1"] is None


def test_overlap_blocked_even_when_surface_and_group_renamed(cases):
    c=cases["SD016"]
    other=dict(c,id="private",question="different",group="unrelated")
    assert any(k[0]=="pair" for k in runner.isolation_keys([c]) & runner.isolation_keys([other]))


@pytest.mark.parametrize("count,reported,claims_ok",[(2,2,True),(2,1,False)])
def test_exact_count_and_unsupported_claim(cases,count,reported,claims_ok):
    from vnbizgraph.chatbot.contracts import AnswerClaim, GroundedAnswer
    from vnbizgraph.chatbot.cypher import Execution, Retrieval
    from vnbizgraph.chatbot.orchestrator import GraphRAGResult
    c=cases["SD031"]
    r=GraphRAGResult(c["question"])
    r.understanding=Interpretation(**dict(draft("aggregation",["PNJ"],["CEO_OF"],1),aggregation="count",expected_label="Person"))
    step=SimpleNamespace(relationship="CEO_OF",direction="incoming",stored_source=("Person",),stored_target=("Organization",))
    r.plan=SimpleNamespace(steps=[step],count_target="source")
    r.links=(SimpleNamespace(resolved=SimpleNamespace(id=c["semantic"]["bindings"][0]["id"]),status="resolved"),)
    r.execution=Execution(Retrieval("success",aggregation={"count":count}),None,0,0)
    text=f"Trong đồ thị có {reported} người."
    r.answer=GroundedAnswer(text,(),claims=(AnswerClaim(text,"graph",(),count=reported,count_unit="source"),))
    checks=score(c,r,None,[])["checks"]
    assert checks["retrieval_exact"]==PASS
    assert checks["grounded_answer"]==(PASS if claims_ok else FAIL)
    assert checks["unsupported_claims"]==(PASS if claims_ok else FAIL)


def test_explicit_degree_definition_and_temporal_year(cases):
    s=cases["SD036"]
    obs=dict(intent="ranking",relations=[],steps=[],hops=None,target_label=None,bindings=[],missed=[],
             aggregation="none",count_target=None,ranking="descending",limit=10,metrics=["degree"])
    assert semantic_checks(s,obs)[0]["ranking"]==UNKNOWN
    obs["degree_definition"]="in_degree + out_degree"
    assert semantic_checks(s,obs)[0]["ranking"]==PASS
    obs.update(temporal_mode="as_of",years=["2018"])
    assert semantic_checks(cases["SD037"],obs)[0]["temporal"]==FAIL


def test_meter_observes_http_tokens_and_omissions(monkeypatch):
    import requests
    replies=[{"prompt_eval_count":30,"eval_count":8},{}]
    monkeypatch.setattr(requests.sessions.Session,"request",lambda *args,**kwargs:SimpleNamespace(ok=True,status_code=200,json=lambda:replies.pop(0)))
    meter=runner.GenerationMeter("http://local")
    with meter.patch:
        with requests.Session() as client:
            client.post("http://local/api/generate")
            client.post("http://local/api/chat")
    assert [c["stage"] for c in meter.calls]==["understanding","answer"]
    assert meter.calls[0]["input_tokens"]==30 and meter.calls[1]["output_tokens"] is None


def public_reply(text, answer):
    return SimpleNamespace(resolved_question=text, answer=answer, graph=SimpleNamespace(uncertain_paths=()))


@pytest.mark.parametrize("prefix", [False, True])
def test_session_short_circuit_has_only_this_turns_response(cases, prefix):
    service = Mock()
    service.core.settings = Settings()
    c = dict(cases["SD045"], prefix_questions=["VinFast là gì?"] if prefix else [])
    stale = GraphRAGResult("old", answer=GroundedAnswer("Old answer", ()))
    service.core.last = stale

    def ask(session_id, text):
        assert service.core.last is None
        if text != c["question"]:
            success = GroundedAnswer("VinFast", (), entity_ids=(c["semantic"]["bindings"][0]["id"],))
            service.core.last = GraphRAGResult(text, execution=Execution(Retrieval("success"), None, 0, 0),
                                               answer=success)
            return public_reply(text, success)
        return public_reply(text, GroundedAnswer("Bạn muốn hỏi về công ty mẹ hay cá nhân điều hành?", (),
                                                  status="clarification_required"))

    service.ask.side_effect = ask
    row = runner.evaluate_case(service, c, None, "session")
    assert [t["orchestrator_executed"] for t in row["turns"]] == ([True, False] if prefix else [False])
    assert row["prefix_ok"] and not row["orchestrator_executed"]
    assert row["checks"]["clarification"] == PASS and row["checks"]["intent"] == UNKNOWN
    assert row["retrieval_status"] is row["understanding"] is row["plan"] is row["paths"] is None
    assert row["relation_stages"] == dict(raw=None, validated=None, planned=None)
    service.reset.assert_called_once_with("session")


@pytest.mark.parametrize("status,expected", [("unsupported_operation", PASS), ("empty", FAIL)])
def test_missing_wire_tokens_preserve_functional_result(cases, monkeypatch, status, expected):
    import requests
    service = Mock()
    service.core.settings = Settings()
    model = service.core.understanding.model
    url = service.core.settings.ollama_base_url.rstrip("/") + "/api/generate"
    monkeypatch.setattr(requests.sessions.Session, "request", lambda *a, **kw: SimpleNamespace(
        status_code=200, ok=True, json=lambda: {"response": '{"relationship_hints":[]}'}))
    model.generate_json.side_effect = lambda: requests.post(url, json={"format":{"properties":{"relationship_hints":{}}}})
    value = Interpretation(**draft("out_of_scope"))
    service.core.understanding.interpret.return_value = value

    def ask(sid, text):
        model.generate_json()
        u = service.core.understanding.interpret(text)
        answer = GroundedAnswer(_STATES[status], (), status=status)
        service.core.last = GraphRAGResult(text, understanding=u, answer=answer,
                                           execution=Execution(Retrieval(status), None, 0, None))
        return public_reply(text, answer)

    service.ask.side_effect = ask
    row = runner.evaluate_case(service, cases["SD047"], None, "budget")
    assert row["checks"]["end_to_end"] == expected
    assert row["accounting_status"] == "unobserved" and row["model_calls"] == 1
    assert row["input_tokens"] is row["output_tokens"] is None
    assert row["relation_stages"]["raw"]["roles"] == row["relation_stages"]["validated"]["roles"] == []


def test_relation_sources_are_independent(cases):
    plan = SimpleNamespace(steps=[SimpleNamespace(relationship="SUBSIDIARY_OF")]*2)
    calls = [dict(relation_request=True,raw='{"relationship_hints":["OWNS"]}'),
             dict(relation_request=False,raw='{"scope":"business"}')]
    layers = runner.stage_relations(cases["SD030"], calls, ["SUBSIDIARY_OF"], plan)
    stats = runner.summarize([dict(checks=dict.fromkeys(runner.METRICS, NA), outcome="success",
                                   relation_stages=layers)])["relation_stages"]
    assert (stats["raw"]["f1"], stats["validated"]["tp"], stats["planned"]["tp"]) == (0,1,2)
    for raw in ("{}", "truncated", '{"relationship_hints":"FOUNDED"}'):
        layers = runner.stage_relations(cases["SD030"], [dict(relation_request=True,raw=raw)], None, plan)
        assert layers["raw"] is layers["validated"] is None and layers["planned"]["tp"] == 2


@pytest.mark.parametrize("field,extra,expected", [
    ("text", "VinFast là công ty con của Apple.", FAIL),
    ("qualifications", "VinFast là công ty con của Apple.", FAIL),
    ("limitations", "Thông tin này cần được giải thích theo cách khác.", UNKNOWN),
])
def test_unbound_prose_on_nonfactual_reply(cases, field, extra, expected):
    status = "unsupported_operation"
    answer = GroundedAnswer(_STATES[status] + " " + extra, (), status=status)
    if field != "text":
        answer = replace(answer, **{field: (extra,)})
    r = GraphRAGResult("test", understanding=Interpretation(**draft("out_of_scope")), answer=answer,
                       execution=Execution(Retrieval(status), None, 0, None))
    checks = score(cases["SD047"], r, None, [])["checks"]
    assert checks["unsupported_claims"] == checks["grounded_answer"] == expected


def zero_edge_case():
    sem = dict(intent="direct_relationship",steps=[dict(relationship="DISMISSED",direction="incoming",
               target_label="Organization")],bindings=[dict(id="X",name="Synthetic",label="Person",role="anchor")],
               target_label="Organization",hops=1,aggregation="none",count_target=None,ranking=None,
               temporal={"mode":"unspecified"})
    empty = dict(action="empty", expected=dict(retrieval="empty",answer="empty"),
                 reference=dict(paths=[],count=None))
    return dict(id="synthetic",question="fixture",prefix_questions=[],semantic=sem,action="unsupported_schema",
                expected=dict(retrieval="unsupported_operation",answer="unsupported_operation"),reference=None,
                accepted_behaviors=[empty])


def zero_edge_db():
    db = Mock()
    db.settings = Settings()
    db.entity_directory.return_value = [dict(id="X",name="Synthetic",aliases=[],labels=["Person"])]
    def read(query, params):
        if "type(e)=$role" in query:
            assert params == {"role":"DISMISSED"}
            return [{"n":0}]
        assert "MATCH audit_path=" in query and "[:DISMISSED]" in query and params == {"anchor":"X"}
        return []
    db._read.side_effect = read
    return db


def test_each_registered_reference_is_verified():
    c = zero_edge_case()
    checked = runner.verify_cases(zero_edge_db(), [c], "development")
    assert [(row["behavior"],row["paths"]) for row in checked] == [("unsupported_schema",None),("empty",0)]
    c["accepted_behaviors"][0]["reference"] = None
    with pytest.raises(ValueError, match="empty path reference"):
        runner.verify_cases(zero_edge_db(), [c], "development")


@pytest.mark.parametrize("status,supported,read,expected", [
    ("unsupported_operation",False,False,PASS), ("unsupported_operation",True,False,FAIL),
    ("empty",True,True,PASS), ("empty",True,False,FAIL), ("empty",False,True,FAIL),
])
def test_registered_behavior_uses_its_own_oracle_and_runtime(status,supported,read,expected):
    c = zero_edge_case()
    service = Mock()
    service.core.settings = Settings()
    service.core.schema.patterns_for.return_value = ["pattern"] if supported else []
    def ask(sid, text):
        answer = GroundedAnswer(_STATES[status], (), status=status)
        service.core.last = GraphRAGResult(text, answer=answer, execution=Execution(
            Retrieval(status), object() if read else None, 0, 0 if read else None))
        return public_reply(text, answer)
    service.ask.side_effect = ask
    db = zero_edge_db()
    row = runner.evaluate_case(service, c, db, "synthetic")
    assert db._read.call_count == 2
    assert row["behavior"] == ("empty" if status=="empty" else "unsupported_schema")
    assert row["checks"]["retrieval_exact"] == expected
