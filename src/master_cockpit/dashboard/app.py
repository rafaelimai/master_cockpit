import os

import requests
import streamlit as st


API_URL = os.getenv("COCKPIT_API_URL", "http://127.0.0.1:8765").rstrip("/")
API_TOKEN = os.getenv("COCKPIT_API_TOKEN")


def api_get(path: str) -> dict | list:
    headers = {"Authorization": f"Bearer {API_TOKEN}"} if API_TOKEN else {}
    response = requests.get(f"{API_URL}{path}", headers=headers, timeout=5)
    response.raise_for_status()
    return response.json()


def metric_value(value, suffix: str = "") -> str:
    return "unknown" if value is None else f"{value}{suffix}"


st.set_page_config(page_title="Master Cockpit", page_icon="🛠️", layout="wide")
st.title("Master Cockpit")
st.caption(f"Read-only · API: {API_URL}")

try:
    health = api_get("/health")
    hardware = api_get("/v1/hardware")
    services = api_get("/v1/services")
except requests.RequestException as error:
    st.error(f"API indisponível: {type(error).__name__}")
    st.stop()

st.subheader("Overview")
cpu = hardware.get("cpu", {})
memory = hardware.get("memory", {})
disk = hardware.get("disk", {})
gpu = hardware.get("gpu", {})
columns = st.columns(5)
columns[0].metric("API", "ready" if health.get("ready") else "unready")
columns[1].metric("CPU", metric_value(cpu.get("percent"), "%"))
columns[2].metric("RAM", metric_value(memory.get("percent"), "%"))
columns[3].metric("Disco", metric_value(disk.get("percent"), "%"))
columns[4].metric("GPU", gpu.get("status", "unknown"))
st.caption(f"Última atualização: {hardware.get('observed_at', 'unknown')}")

st.subheader("Hardware")
st.json({"cpu": cpu, "memory": memory, "disk": disk, "gpu": gpu}, expanded=False)

st.subheader("Serviços")
if not services:
    st.info("Nenhum serviço configurado.")
else:
    for service in services:
        readiness = service.get("readiness", {})
        status = readiness.get("status", "unknown")
        st.write(f"**{service.get('display_name', service.get('id'))}** · {status} · {service.get('ownership', 'unknown')}")
        st.caption(f"Endpoint: {service.get('endpoint') or 'unknown'}")

st.link_button("Abrir OpenAPI", f"{API_URL}/docs")

