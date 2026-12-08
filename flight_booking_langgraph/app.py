import streamlit as st

from graph import SYSTEM, chat

st.set_page_config(page_title="Flight booking", page_icon="✈")
st.title("Flight booking")
st.caption("LangGraph agent. Search, compare prices, then book the lowest fare.")

if "history" not in st.session_state:
    st.session_state.history = [{"role": "system", "content": SYSTEM}]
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
    st.session_state.history.append({"role": "user", "content": prompt})
    st.session_state.visible.append({"role": "user", "content": prompt})
    with st.spinner("Checking flights..."):
        state, answer = chat(st.session_state.history)
    st.session_state.history = state["message_history"]
    st.session_state.visible.append({
        "role": "assistant",
        "content": answer,
        "tools": state["tool_log"],
    })
    st.rerun()
