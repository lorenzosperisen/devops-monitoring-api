import streamlit as st
import requests
import pandas as pd
import time

API_URL = "http://localhost:8000"

st.set_page_config(page_title="DevOps Monitor Dashboard", layout="wide")
st.title("DevOps Monitoring Dashboard MVP")

tab1, tab2 = st.tabs(["Metrics", "Servers"])

@st.cache_data(ttl=2)
def fetch_metrics():
    try:
        response = requests.get(f"{API_URL}/metrics", timeout=1.5)
        if response.status_code == 200:
            return response.json()
    except requests.RequestException:
        pass
    return None

@st.cache_data(ttl=5)
def fetch_servers():
    try:
        response = requests.get(f"{API_URL}/servers", timeout=2.0)
        if response.status_code == 200:
            return response.json()
    except requests.RequestException:
        pass
    return []

if "cpu_history" not in st.session_state:
    st.session_state.cpu_history = []
if "memory_history" not in st.session_state:
    st.session_state.memory_history = []

with tab1:
    metrics = fetch_metrics()
    if metrics:
        col1, col2, col3 = st.columns(3)
        col1.metric("CPU Usage", f"{metrics['cpu_percent']}%")
        col2.metric("Memory Usage", f"{metrics['memory_percent']}%", f"{metrics['memory_used_gb']} GB")
        col3.metric("Disk Usage", f"{metrics['disk_percent']}%")
        
        st.session_state.cpu_history.append(metrics['cpu_percent'])
        st.session_state.memory_history.append(metrics['memory_percent'])
        
        if len(st.session_state.cpu_history) > 60:
            st.session_state.cpu_history.pop(0)
        if len(st.session_state.memory_history) > 60:
            st.session_state.memory_history.pop(0)
            
        chart_data = pd.DataFrame({
            "CPU %": st.session_state.cpu_history,
            "Memory %": st.session_state.memory_history
        })
        st.line_chart(chart_data)
    else:
        st.error("Unable to contact backend API.")
        
    time.sleep(2)
    st.rerun()

with tab2:
    st.subheader("Monitored Servers")
    servers = fetch_servers()
    
    if servers:
        df = pd.DataFrame(servers)
        def style_status(val):
            if val == "UP":
                return "background-color: #d4edda; color: #155724;"
            elif val == "DEGRADED":
                return "background-color: #fff3cd; color: #856404;"
            elif val == "DOWN":
                return "background-color: #f8d7da; color: #721c24;"
            return ""
            
        styled_df = df.style.applymap(style_status, subset=["status"])
        st.dataframe(styled_df, use_container_width=True)
    else:
        st.info("No servers registered.")
        
    st.markdown("---")
    col_form, col_check = st.columns(2)
    
    with col_form:
        st.subheader("Register New Server")
        with st.form("register_form", clear_on_submit=True):
            name = st.text_input("Server Name")
            host = st.text_input("Host / IP")
            port = st.number_input("Port", min_value=1, max_value=65535, value=8080)
            api_key = st.text_input("API Key (X-API-Key)", type="password", value="ops-secret")
            submit = st.form_submit_with_button("Register Server")
            
            if submit:
                headers = {"X-API-Key": api_key}
                payload = {"name": name, "host": host, "port": int(port)}
                try:
                    res = requests.post(f"{API_URL}/servers", json=payload, headers=headers)
                    if res.status_code == 201:
                        st.success("Server registered successfully.")
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error(f"Failed to register server: {res.json().get('detail')}")
                except requests.RequestException as e:
                    st.error(f"Connection error: {e}")
                    
    with col_check:
        st.subheader("Manual Health Check")
        if servers:
            server_options = {s["name"]: s["id"] for s in servers}
            selected_server_name = st.selectbox("Select Server", options=list(server_options.keys()))
            server_id = server_options[selected_server_name]
            
            if st.button("Trigger Immediate Check"):
                try:
                    res = requests.post(f"{API_URL}/servers/{server_id}/check")
                    if res.status_code == 200:
                        updated_server = res.json()
                        st.success(f"Status updated: {updated_server['status']}")
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error("Failed to run check.")
                except requests.RequestException as e:
                    st.error(f"Error: {e}")
        else:
            st.text("Add a server to enable manual checking.")