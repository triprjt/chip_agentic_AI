import json

from client import client, model
from tool_definitions import TOOLS
from tools import TOOL_REGISTRY

MAX_ITERATIONS = 10

INSTRUCTIONS = """
You are an employee policy assistant.
Use tools to retrieve employee-specific information.
Never invent company policies or leave balances.
Use the retrieved information to answer questions.
If information is missing, acknowledge it.
"""


def run_agent(user_query):
    messages = [{"role": "user", "content": user_query}]

    for _ in range(MAX_ITERATIONS):
        response = client.responses.create(
            model=model,
            instructions=INSTRUCTIONS,
            input=messages,
            tools=TOOLS,
            parallel_tool_calls=True,
        )
        messages.extend(response.output)
        tool_calls = [item for item in response.output if item.type == "function_call"]
        if not tool_calls:
            if response.status == "completed":
                return response.output_text
            return "The model did not complete the task."
        for call in tool_calls:
            try:
                arguments = json.loads(call.arguments)
                result = TOOL_REGISTRY[call.name](**arguments)
            except Exception:
                result = {"error": "Tool execution failed"}
            messages.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(result),
            })

    return "Maximum iteration limit reached."


if __name__ == "__main__":
    print(run_agent(
        "I am employee EMP101. How many leaves can I carry forward?"
    ))
