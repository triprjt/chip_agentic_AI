import streamlit as st

from client import tracer_provider
from main import SYSTEM, run_agent

st.set_page_config(page_title="Flight booking", page_icon="✈")
st.title("Flight booking")
st.caption("Search, compare prices, then book the lowest fare.")

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": SYSTEM}]
    st.session_state.visible = []

for item in st.session_state.visible:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])
        if item.get("tools"):
            with st.expander("Tools used"):
                for tool in item["tools"]:
                    st.markdown(f"**{tool['name']}** `{tool['arguments']}`")
                    st.write(tool["result"])

prompt = st.chat_input("Where do you want to fly?")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.visible.append({"role": "user", "content": prompt})
    with st.spinner("Checking flights..."):
        answer, tool_log = run_agent(st.session_state.messages)
    tracer_provider.force_flush()
    st.session_state.visible.append({
        "role": "assistant",
        "content": answer,
        "tools": tool_log,
    })
    st.rerun()
