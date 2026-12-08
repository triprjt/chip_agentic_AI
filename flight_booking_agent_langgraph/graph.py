import json
import os
from typing import Literal

from langgraph.graph import END, START, StateGraph
from openinference.semconv.trace import OpenInferenceSpanKindValues, SpanAttributes
from opentelemetry import trace
from typing_extensions import TypedDict

from client import client, tracer_provider
from tools import SYSTEM, execute_tool, tool_message, tools

tracer = trace.get_tracer("flight-booking")


class State(TypedDict):
    message_history: list
    tool_log: list
    tool_calls: list
    errors: list
    edge_cases: list


def state_view(state):
    return {
        "message_history": state.get("message_history", []),
        "tool_log": state.get("tool_log", []),
        "tool_calls": state.get("tool_calls", []),
        "errors": state.get("errors", []),
        "edge_cases": state.get("edge_cases", []),
    }


def record_state(span, name, kind, before, after):
    span.set_attribute(SpanAttributes.OPENINFERENCE_SPAN_KIND, kind.value)
    span.set_attribute(SpanAttributes.GRAPH_NODE_NAME, name)
    span.set_attribute(SpanAttributes.INPUT_MIME_TYPE, "application/json")
    span.set_attribute(SpanAttributes.OUTPUT_MIME_TYPE, "application/json")
    span.set_attribute(SpanAttributes.INPUT_VALUE, json.dumps(state_view(before), default=str))
    span.set_attribute(SpanAttributes.OUTPUT_VALUE, json.dumps(state_view(after), default=str))


def llm_node(state: State) -> dict:
    with tracer.start_as_current_span("llm_node") as span:
        update = call_llm(state)
        record_state(span, "llm_node", OpenInferenceSpanKindValues.CHAIN, state, {**state, **update})
        return update


def call_llm(state: State) -> dict:
    response = client.chat.completions.create(
        model=os.environ["OPENAI_MODEL"],
        messages=state["message_history"],
        tools=tools,
    )
    message = response.choices[0].message
    if not message.tool_calls:
        return {
            "message_history": state["message_history"] + [
                {"role": "assistant", "content": message.content or ""}
            ],
            "tool_calls": [],
        }
    calls = [
        {
            "id": tool_call.id,
            "type": "function",
            "function": {
                "name": tool_call.function.name,
                "arguments": tool_call.function.arguments,
            },
        }
        for tool_call in message.tool_calls
    ]
    return {
        "message_history": state["message_history"] + [
            {"role": "assistant", "content": message.content, "tool_calls": calls}
        ],
        "tool_calls": calls,
    }


def tool_node(state: State) -> dict:
    with tracer.start_as_current_span("tool_node") as span:
        update = run_tools(state)
        record_state(span, "tool_node", OpenInferenceSpanKindValues.TOOL, state, {**state, **update})
        return update


def run_tools(state: State) -> dict:
    history = list(state["message_history"])
    tool_log = list(state["tool_log"])
    errors = list(state["errors"])
    edge_cases = list(state["edge_cases"])
    for tool_call in state["tool_calls"]:
        name = tool_call["function"]["name"]
        try:
            arguments = json.loads(tool_call["function"]["arguments"] or "{}")
            result = execute_tool(name, arguments)
        except Exception as error:
            arguments = {}
            result = str(error)
            errors.append({"tool": name, "error": result})
        if isinstance(result, str) and result.endswith("."):
            edge_cases.append({"tool": name, "result": result})
        tool_log.append({"name": name, "arguments": arguments, "result": result})
        history.append(tool_message(tool_call, result))
    return {
        "message_history": history,
        "tool_log": tool_log,
        "tool_calls": [],
        "errors": errors,
        "edge_cases": edge_cases,
    }


def route_llm(state: State) -> Literal["tool_node", "__end__"]:
    if state["tool_calls"] and len(state["tool_log"]) < 12:
        return "tool_node"
    return END


builder = StateGraph(State)
builder.add_node("llm_node", llm_node)
builder.add_node("tool_node", tool_node)
builder.add_edge(START, "llm_node")
builder.add_conditional_edges("llm_node", route_llm)
builder.add_edge("tool_node", "llm_node")
graph = builder.compile()


def chat(message_history):
    state = graph.invoke({
        "message_history": message_history,
        "tool_log": [],
        "tool_calls": [],
        "errors": [],
        "edge_cases": [],
    })
    tracer_provider.force_flush()
    answer = ""
    for message in reversed(state["message_history"]):
        if message.get("role") == "assistant" and message.get("content"):
            answer = message["content"]
            break
    return state, answer


def run(user_text):
    state, _answer = chat([
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user_text},
    ])
    return state


if __name__ == "__main__":
    result = run("I want to go from Rome to London on 20th dec. Book me the best flight. Passenger name is Rajat.")
    for item in result["tool_log"]:
        print(item["name"], item["arguments"])
        print(item["result"])
    print(result["message_history"][-1]["content"])
