# chip_agentic_AI

Each agent is in its own folder.

- Employee policy assistant — OpenAI. `employee_policy_assistant_openai`
- Weather agent — OpenAI. `weather_agent_openai`
- Flight booking agent — OpenAI. `flight_booking_agent_openai`
- Flight booking agent — LangGraph. `flight_booking_agent_langgraph`
- Flight booking agent — LangChain. `flight_booking_agent_langchain`
- RAG keyword search — LangGraph. `rag_keyword_search_langgraph`
- RAG PDF agent — LangGraph. `rag_pdf_agent_langgraph`
- RAG keyword agent — OpenAI. `rag_keyword_agent_openai`
- RAG context agent — OpenAI. `rag_context_agent_openai`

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

cd ../rag_keyword_search_langgraph
uv sync
uv run streamlit run app.py --server.address 127.0.0.1 --server.port 8506

cd ../rag_pdf_agent_langgraph
uv sync
uv run python agent.py

cd ../rag_keyword_agent_openai
uv sync

cd ../rag_context_agent_openai
uv sync
```
