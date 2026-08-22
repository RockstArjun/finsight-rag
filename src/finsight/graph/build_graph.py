"""
Compiles the LangGraph StateGraph: registers all nodes from nodes.py, wires
the conditional edges from edges.py, sets the entry point, and attaches a
checkpointer (langgraph.checkpoint.sqlite.SqliteSaver) so multi-turn
conversations persist across requests.

This is the file that turns the architecture diagram into an executable
graph.compile() object consumed by finsight/api/main.py.
"""

from langgraph.graph import StateGraph, END

from finsight.graph.state import FinSightState


def build_graph(llm, vector_store, bm25_index, reranker, config: dict):
    graph = StateGraph(FinSightState)
    # TODO: graph.add_node(...) for every node in nodes.build_node_map()
    # TODO: graph.add_conditional_edges(...) using edges.py routing functions
    # TODO: graph.set_entry_point("guardrail_input")
    raise NotImplementedError
