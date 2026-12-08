# chip_agentic_AI

Each agent is in its own folder.

- Employee policy assistant — OpenAI. `employee_policy_assistant_openai`
- Weather agent — OpenAI. `weather_agent_openai`
- Flight booking agent — OpenAI. `flight_booking_agent_openai`
- Flight booking agent — LangGraph. `flight_booking_agent_langgraph`
- Flight booking agent — LangChain. `flight_booking_agent_langchain`

Copy the `env.example` inside a folder to `.env` and add your key before running that agent.

```bash
cd employee_policy_assistant_openai
pip install -r requirements.txt
python agent.py

cd ../weather_agent_openai
uv sync
uv run python main.py "What is the weather in Bengaluru, India?"

cd ../flight_booking_agent_openai
pip install openai python-dotenv arize-phoenix-otel openinference-instrumentation-openai streamlit
python main.py

cd ../flight_booking_agent_langgraph
pip install openai python-dotenv langgraph arize-phoenix-otel openinference-instrumentation-openai streamlit
python graph.py

cd ../flight_booking_agent_langchain
pip install -r requirements.txt
uvicorn api:app --reload
```
