"""LangGraph entry point exposed to LangGraph Agent Server / Studio."""
from langgraph.graph import StateGraph, END
from .services.ai_analysis import AnalysisState, _retrieve_node, _reason_node

builder = StateGraph(AnalysisState)
builder.add_node("retrieve_evidence", _retrieve_node)
builder.add_node("reason_over_evidence", _reason_node)
builder.set_entry_point("retrieve_evidence")
builder.add_edge("retrieve_evidence", "reason_over_evidence")
builder.add_edge("reason_over_evidence", END)
graph = builder.compile()
