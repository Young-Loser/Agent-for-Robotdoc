from __future__ import annotations

from typing import Callable

from .nodes import (
    analyze_query_node,
    assemble_final_response_node,
    consolidate_evidence_node,
    generate_answer_node,
    plan_generation_node,
    plan_retrieval_node,
    retrieve_candidates_node,
    verify_answer_node,
)
from .state import AgentRuntimeState
from ..schemas import QueryRequest, RuntimeTrace


NODE_SEQUENCE: list[Callable[[AgentRuntimeState], AgentRuntimeState]] = [
    analyze_query_node,
    plan_retrieval_node,
    retrieve_candidates_node,
    consolidate_evidence_node,
    plan_generation_node,
    generate_answer_node,
    verify_answer_node,
    assemble_final_response_node,
]


def run_agent_workflow(request: QueryRequest, *, use_langgraph: bool = False) -> AgentRuntimeState:
    if use_langgraph:
        graph = build_runtime_graph()
        return graph.invoke({"request": request, "trace": RuntimeTrace(), "errors": []})

    state: AgentRuntimeState = {
        "request": request,
        "trace": RuntimeTrace(),
        "errors": [],
    }
    for node in NODE_SEQUENCE:
        state = node(state)
    return state


def build_runtime_graph():
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise ImportError(
            "LangGraph is not installed in the current environment. "
            "Install `langgraph` in the robotrag environment to compile the formal runtime graph."
        ) from exc

    graph = StateGraph(AgentRuntimeState)
    graph.add_node("analyze_query", analyze_query_node)
    graph.add_node("plan_retrieval", plan_retrieval_node)
    graph.add_node("retrieve_candidates", retrieve_candidates_node)
    graph.add_node("consolidate_evidence", consolidate_evidence_node)
    graph.add_node("plan_generation", plan_generation_node)
    graph.add_node("generate_answer", generate_answer_node)
    graph.add_node("verify_answer", verify_answer_node)
    graph.add_node("assemble_final_response", assemble_final_response_node)

    graph.add_edge(START, "analyze_query")
    graph.add_edge("analyze_query", "plan_retrieval")
    graph.add_edge("plan_retrieval", "retrieve_candidates")
    graph.add_edge("retrieve_candidates", "consolidate_evidence")
    graph.add_edge("consolidate_evidence", "plan_generation")
    graph.add_edge("plan_generation", "generate_answer")
    graph.add_edge("generate_answer", "verify_answer")
    graph.add_edge("verify_answer", "assemble_final_response")
    graph.add_edge("assemble_final_response", END)
    return graph.compile()
