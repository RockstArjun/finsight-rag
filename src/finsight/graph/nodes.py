"""
Wraps each agent/tool as a LangGraph node function: `def node(state) -> dict`.
Keeps graph wiring (build_graph.py) free of agent construction details —
nodes.py is where agents are instantiated with their config and bound into
plain callables the StateGraph can register.
"""


def build_node_map(llm, vector_store, bm25_index, reranker, config: dict) -> dict:
    """Returns {node_name: callable(state) -> dict} for every node in the graph."""
    raise NotImplementedError
