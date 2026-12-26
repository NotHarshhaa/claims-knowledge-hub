"""The claim analysis workflow.

claim_intake -> claim_analyzer -> retrieval_engine -> relevance_evaluator
    strong matches -> comparison_engine    -+
    weak matches   -> uncertainty_analysis -+-> evidence_validator
    no match       -> no_match_response    -+
evidence_validator
    conflicting -> human_review -> investigation_planner
    verified    -> investigation_planner
investigation_planner -> response_generator
"""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.graph import nodes
from app.graph.edges import route_by_evidence, route_by_relevance
from app.graph.state import AnalysisState, RunContext


@lru_cache
def build_workflow():
    graph = StateGraph(AnalysisState, context_schema=RunContext)
    for node in (
        nodes.claim_intake,
        nodes.claim_analyzer,
        nodes.retrieval_engine,
        nodes.relevance_evaluator,
        nodes.comparison_engine,
        nodes.uncertainty_analysis,
        nodes.no_match_response,
        nodes.evidence_validator,
        nodes.human_review,
        nodes.investigation_planner,
        nodes.response_generator,
    ):
        graph.add_node(node.__name__, node)

    graph.add_edge(START, "claim_intake")
    graph.add_edge("claim_intake", "claim_analyzer")
    graph.add_edge("claim_analyzer", "retrieval_engine")
    graph.add_edge("retrieval_engine", "relevance_evaluator")
    graph.add_conditional_edges("relevance_evaluator", route_by_relevance)
    for source in ("comparison_engine", "uncertainty_analysis", "no_match_response"):
        graph.add_edge(source, "evidence_validator")
    graph.add_conditional_edges("evidence_validator", route_by_evidence)
    graph.add_edge("human_review", "investigation_planner")
    graph.add_edge("investigation_planner", "response_generator")
    graph.add_edge("response_generator", END)
    return graph.compile()
