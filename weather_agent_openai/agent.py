"""A simple weather agent using OpenAI function calling and Open-Meteo."""
import json
import os

import requests
from dotenv import load_dotenv
from openai import OpenAI
from phoenix.otel import register
from openinference.instrumentation.openai import OpenAIInstrumentor

load_dotenv()

# Register Phoenix before making OpenAI calls.
endpoint = os.getenv('PHOENIX_COLLECTOR_ENDPOINT', 'http://localhost:6006').rstrip('/')
provider = register(project_name=os.getenv('PHOENIX_PROJECT_NAME', 'weather-agent'),
                    endpoint=endpoint + '/v1/traces', batch=True, verbose=False)
OpenAIInstrumentor().instrument(tracer_provider=provider)
tracer = provider.get_tracer(__name__)
client = OpenAI()
model = os.getenv('OPENAI_MODEL', 'gpt-4.1-mini')

# Tell the model what the weather function does and what input it needs.
tools = [{
    'type': 'function',
    'name': 'get_weather',
    'description': 'Get current weather for a city. Include the country or region if known.',
    'parameters': {
        'type': 'object',
        'properties': {'location': {'type': 'string', 'description': 'City, optionally followed by region or country'}},
        'required': ['location'],
        'additionalProperties': False,
    },
    'strict': True,
}]


@tracer.start_as_current_span('get_weather', attributes={'openinference.span.kind': 'TOOL'})
def get_weather(location):
    """Find a location and fetch its current weather from Open-Meteo."""
    response = requests.get(
        'https://geocoding-api.open-meteo.com/v1/search',
        params={'name': location, 'count': 1}, timeout=15,
    )
    response.raise_for_status()
    places = response.json().get('results', [])
    if not places:
        return {'error': f'Location not found: {location}'}
    place = places[0]
    response = requests.get(
        'https://api.open-meteo.com/v1/forecast',
        params={
            'latitude': place['latitude'], 'longitude': place['longitude'],
            'current': 'temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m',
            'timezone': 'auto',
        }, timeout=15,
    )
    response.raise_for_status()
    forecast = response.json()
    return {
        'location': ', '.join(filter(None, [place['name'], place.get('admin1'), place.get('country')])),
        'timezone': forecast['timezone'],
        'current': forecast['current'],
        'units': forecast['current_units'],
        'source': 'Open-Meteo',
    }

#remove this...too complicated
@tracer.start_as_current_span('weather_agent', attributes={'openinference.span.kind': 'CHAIN'})
def ask_weather(prompt):
    response = client.responses.create(
        model=model, input=prompt, tools=tools, parallel_tool_calls=False,
        instructions='Use the weather tool for current conditions. Include the location, local time and units.',
    )
    for item in response.output:
        if item.type == 'function_call':
            weather = get_weather(**json.loads(item.arguments))
            response = client.responses.create(
                model=model,
                previous_response_id=response.id,
                input=[{'type': 'function_call_output', 'call_id': item.call_id, 'output': json.dumps(weather)}],
            )
            break
    return response.output_text
