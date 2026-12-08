"""A small LangGraph hello-world workflow."""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    name: str
    greeting: str


def say_hello(state: State):
    return {"greeting": f"Hello, {state.get('name') or 'world'}!"}


builder = StateGraph(State)
builder.add_node("say_hello", say_hello)
builder.add_edge(START, "say_hello")
builder.add_edge("say_hello", END)
graph = builder.compile()
