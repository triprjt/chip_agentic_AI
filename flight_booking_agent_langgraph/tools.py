import json

FLIGHTS = [
    {"flight_id": "AZ204", "origin": "Rome", "destination": "London", "date": "2026-12-20", "depart": "08:10", "arrive": "10:05", "price": 180},
    {"flight_id": "BA555", "origin": "Rome", "destination": "London", "date": "2026-12-20", "depart": "14:40", "arrive": "16:30", "price": 145},
    {"flight_id": "U2456", "origin": "Rome", "destination": "London", "date": "2026-12-20", "depart": "19:15", "arrive": "21:05", "price": 210},
    {"flight_id": "FR256", "origin": "Prague", "destination": "Manchester", "date": "2026-12-25", "depart": "09:40", "arrive": "11:05", "price": 132},
]
PASSENGERS = {}
BOOKINGS = {}

SYSTEM = (
    "You are a flight booking agent. Search flights and check prices first, then save "
    "the passenger and book the lowest-priced flight. Ask for the passenger name before "
    "saving or booking. Do not invent a passenger name."
)


def search_tool(origin, destination, date):
    requested = date.lower()
    matches = []
    for flight in FLIGHTS:
        same_route = (
            flight["origin"].lower() == origin.lower()
            and flight["destination"].lower() == destination.lower()
        )
        day = flight["date"].rsplit("-", 1)[-1]
        same_day = flight["date"] in date or (day in requested and ("dec" in requested or "12" in requested))
        if same_route and same_day:
            matches.append({
                "flight_id": flight["flight_id"],
                "origin": flight["origin"],
                "destination": flight["destination"],
                "date": flight["date"],
                "depart": flight["depart"],
                "arrive": flight["arrive"],
            })
    return matches or "No flights found."


def price_information_tool(flight_id):
    for flight in FLIGHTS:
        if flight["flight_id"] == flight_id:
            return {"flight_id": flight_id, "price_eur": flight["price"]}
    return "Flight not found."


def user_detail_tool(passenger_name):
    PASSENGERS[passenger_name] = {"passenger_name": passenger_name}
    return PASSENGERS[passenger_name]


def flight_booking_tool(flight_id, passenger_name):
    if passenger_name not in PASSENGERS:
        return "Save the passenger with user_detail_tool before booking."
    flight = next((item for item in FLIGHTS if item["flight_id"] == flight_id), None)
    if not flight:
        return "Flight not found."
    reference = f"BK-{flight_id}-{len(BOOKINGS) + 1}"
    BOOKINGS[reference] = {
        "booking_reference": reference,
        "flight_id": flight_id,
        "passenger_name": passenger_name,
        "origin": flight["origin"],
        "destination": flight["destination"],
        "date": flight["date"],
        "depart": flight["depart"],
        "price_eur": flight["price"],
    }
    return BOOKINGS[reference]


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


def tool_message(tool_call, result):
    return {
        "role": "tool",
        "tool_call_id": tool_call["id"],
        "content": json.dumps(result),
    }
