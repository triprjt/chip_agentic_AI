"""Ask the weather agent a question from the terminal."""
import sys
from agent import ask_weather

question = ' '.join(sys.argv[1:]) if len(sys.argv) > 1 else input('Ask about the weather: ')
print(ask_weather(question))
