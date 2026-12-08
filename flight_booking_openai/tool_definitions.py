FLIGHTS = [
    {"flight_id": "AZ204", "origin": "Rome", "destination": "London", "date": "2026-12-20", "depart": "08:10", "arrive": "10:05", "price": 180},
    {"flight_id": "BA555", "origin": "Rome", "destination": "London", "date": "2026-12-20", "depart": "14:40", "arrive": "16:30", "price": 145},
    {"flight_id": "U2456", "origin": "Rome", "destination": "London", "date": "2026-12-20", "depart": "19:15", "arrive": "21:05", "price": 210},
    {"flight_id": "FR256", "origin": "Prague", "destination": "Manchester", "date": "2026-12-25", "depart": "09:40", "arrive": "11:05", "price": 132},
]
PASSENGERS = {}
BOOKINGS = {}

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
