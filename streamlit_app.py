import streamlit as st
import requests
import time
import matplotlib.pyplot as plt

API_BASE = "http://localhost:8000"

st.title("CodeXRay Live Monitoring Dashboard")

session_id = st.text_input("Session ID", "")

refresh_rate = st.slider("Auto Refresh (seconds)", 1, 10, 3)

placeholder = st.empty()

while True:
    if session_id:
        try:
            r = requests.get(f"{API_BASE}/metrics", params={"session_id": session_id})
            if r.status_code == 200:
                data = r.json()
                cpu = data["cpu"]
                mem = data["memory"]

                with placeholder.container():
                    st.subheader("System Metrics")
                    st.write(f"CPU Usage: {cpu}%")
                    st.write(f"Memory Usage: {mem}%")

                    fig = plt.figure()
                    plt.bar(["CPU", "Memory"], [cpu, mem])
                    st.pyplot(fig)

            else:
                st.error(r.json()["detail"])
        except Exception as e:
            st.error("Error connecting to backend")

    time.sleep(refresh_rate)
