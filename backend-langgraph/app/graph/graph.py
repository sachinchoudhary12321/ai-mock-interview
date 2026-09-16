from contextlib import ExitStack

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

from app.config import settings
from app.graph.state import InterviewState
from app.graph.nodes import (
    generate_question_node,
    await_answer_node,
    evaluate_answer_node,
    route_after_answer,
    set_difficulty_hint_node,
    mark_complete_node,
)

# ---------- Graph topology ----------
#
#   START
#     |
#     v
#   generate_question   <--------------------------+
#     |  (LLM call + reference answer, NO interrupt)  |
#     v                                            |
#   await_answer                                   |
#     |  (ONLY interrupt() — safe to re-run)       |
#     v                                            |
#   evaluate_answer                                |
#     |  (LLM call with ground truth, NO interrupt)|
#     v                                            |
#   route_after_answer                             |
#     "continue" --> set_difficulty_hint ----------+
#     "complete" --> mark_complete --> END

builder = StateGraph(InterviewState)

builder.add_node("generate_question", generate_question_node)
builder.add_node("await_answer",      await_answer_node)
builder.add_node("evaluate_answer",   evaluate_answer_node)
builder.add_node("set_difficulty_hint", set_difficulty_hint_node)
builder.add_node("mark_complete",     mark_complete_node)

builder.add_edge(START,               "generate_question")
builder.add_edge("generate_question", "await_answer")
builder.add_edge("await_answer",      "evaluate_answer")
builder.add_conditional_edges(
    "evaluate_answer",
    route_after_answer,
    {"continue": "set_difficulty_hint", "complete": "mark_complete"},
)
builder.add_edge("set_difficulty_hint", "generate_question")
builder.add_edge("mark_complete",       END)

# ---------- App-lifetime checkpointer ----------
# SqliteSaver is a context manager — open once at FastAPI startup via ExitStack,
# keep alive for the process lifetime, close cleanly at shutdown.

_stack  = ExitStack()
_graph  = None


def init_graph():
    global _graph
    checkpointer = _stack.enter_context(
        SqliteSaver.from_conn_string(settings.CHECKPOINT_DB_PATH)
    )
    _graph = builder.compile(checkpointer=checkpointer)
    return _graph


def get_graph():
    if _graph is None:
        raise RuntimeError("Graph not initialised — call init_graph() at startup.")
    return _graph


def close_graph():
    _stack.close()
