"""Simple Streamlit interface for the weather agent."""
import os
import streamlit as st
from agent import ask_weather

st.set_page_config(page_title='Weather agent', page_icon='🌤️')
st.title('🌤️ Weather agent')
st.caption('Ask about current weather in any city, using Open-Meteo.')

with st.sidebar:
    st.subheader('Phoenix tracing')
    endpoint = os.getenv('PHOENIX_COLLECTOR_ENDPOINT', 'http://localhost:6006').rstrip('/')
    st.link_button('Open Phoenix', endpoint)
    st.caption(f"Project: {os.getenv('PHOENIX_PROJECT_NAME', 'weather-agent')}")
    st.caption('Traces include the question and weather results.')

with st.form('weather_form'):
    question = st.text_input('Your question', placeholder='What is the weather in Bengaluru, India?')
    submitted = st.form_submit_button('Get weather', type='primary')

if submitted:
    if not question.strip():
        st.warning('Enter a city or weather question.')
    else:
        try:
            with st.spinner('Checking the weather...'):
                answer = ask_weather(question)
            st.subheader('Current conditions')
            st.write(answer)
        except Exception as exc:
            st.error(f'Could not get the weather: {exc}')

st.caption('Each question is independent. Include a country or region to identify the city.')
