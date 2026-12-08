import json
import os

from client import client, tracer_provider

# goal: to create a flight ticket booking agent

# example: user says: "I want to go from Rome to London on 20th dec. Book me the best flight"

# agent: search for all possible flights | search for the price information on the given 
# date | input user's information into the flight ticket booking system | get user's flight booking 


# search_tool | price_information_tool | user'_detail_tool | flight_booking_detail_tool

# step 1: create the tools 
# step 2: create a tool definition
# step 3: tell the AI agent about your tool definition
# step 4: create a python logic which executes the tools, get the output and sends it to the AI agent, 
# and keeps on doing this until the task is complete



def initiate_AI_Client():
    return client



tools = [
    {
        "type": "function",
        "function": {
            "name": "search_tool",
            "description": "Search flights for an origin, destination, and date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {"type": "string", "description": "Departure city"},
                    "destination": {"type": "string", "description": "Arrival city"},
                    "date": {"type": "string", "description": "Travel date"},
                },
                "required": ["origin", "destination", "date"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "price_information_tool",
            "description": "Get the price of one flight.",
            "parameters": {
                "type": "object",
                "properties": {
                    "flight_id": {"type": "string", "description": "Flight id from search_tool"},
                },
                "required": ["flight_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "user_detail_tool",
            "description": "Save the passenger name in the booking system.",
            "parameters": {
                "type": "object",
                "properties": {
                    "passenger_name": {"type": "string", "description": "Passenger name"},
                },
                "required": ["passenger_name"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "flight_booking_tool",
            "description": "Book a flight for a saved passenger and return the ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "flight_id": {"type": "string", "description": "Flight id to book"},
                    "passenger_name": {"type": "string", "description": "Passenger saved by user_detail_tool"},
                },
                "required": ["flight_id", "passenger_name"],
                "additionalProperties": False,
            },
        },
    },
]


SYSTEM = (
    "You are a flight booking agent. Search flights and check prices first, then save "
    "the passenger and book the lowest-priced flight. Ask for the passenger name before "
    "saving or booking. Do not invent a passenger name."
)


def execute_tool(name, arguments):
    if name == "search_tool":
        return search_tool(**arguments)
    if name == "price_information_tool":
        return price_information_tool(**arguments)
    if name == "user_detail_tool":
        return user_detail_tool(**arguments)
    if name == "flight_booking_tool":
        return flight_booking_tool(**arguments)
    return "Unknown tool."


# tool harness logic(get tool results-> sends to the AI agent -> until the task is completed)
def run_agent(messages):
    ai = initiate_AI_Client()
    tool_log = []
    answer = ""
    for _ in range(8):
        response = ai.chat.completions.create(
            model=os.environ["OPENAI_MODEL"],
            messages=messages,
            tools=tools,
        )
        message = response.choices[0].message
        if not message.tool_calls:
            answer = message.content or ""
            messages.append({"role": "assistant", "content": answer})
            break
        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in message.tool_calls
            ],
        })
        for tool_call in message.tool_calls:
            name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments or "{}")
            result = execute_tool(name, arguments)
            tool_log.append({"name": name, "arguments": arguments, "result": result})
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result),
            })
    return answer, tool_log


if __name__ == "__main__":
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": "I want to go from Rome to London on 20th dec. Book me the best flight",
        },
    ]
    answer, tool_log = run_agent(messages)
    for item in tool_log:
        print(item["name"], item["arguments"])
        print(item["result"])
    print(answer)
    tracer_provider.force_flush()
