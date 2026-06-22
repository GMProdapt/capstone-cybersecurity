import streamlit as st
import requests
import json
import pandas as pd
from datetime import datetime

API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="Cyber Incident Response Assistant",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ AI-Powered Cybersecurity Incident Response Assistant")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuration")
    api_url = st.text_input("API URL", value=API_BASE)
    st.divider()
    st.header("📊 System Status")
    try:
        resp = requests.get(f"{api_url}/api/health", timeout=5)
        if resp.status_code == 200:
            st.success("✅ Backend Connected")
            st.metric("Incidents Loaded", resp.json().get("incidents_loaded", 0))
        else:
            st.error("❌ Backend Error")
    except:
        st.error("❌ Backend Not Available")
    st.divider()
    st.header("📈 Feedback Stats")
    try:
        stats_resp = requests.get(f"{api_url}/api/feedback/stats", timeout=5)
        stats = stats_resp.json()
        st.metric("Total Feedback", stats.get("total_feedback", 0))
        st.metric("Helpful %", f"{stats.get('helpful_percentage', 0)}%")
    except:
        st.caption("No feedback data yet")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔍 Incident Search",
    "🤖 Agent Analysis",
    "⚡ Full Workflow",
    "📝 Report Incident",
    "📋 Feedback & Learning"
])

# Tab 1: Incident Search
with tab1:
    st.header("🔍 Incident Similarity Search")
    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_area("Describe the security incident:", height=100,
                             placeholder="e.g., SQL injection attempt on our login page targeting user database...")
    with col2:
        search_type = st.radio("Search Type", ["Hybrid", "Semantic"])
        top_k = st.slider("Results", 1, 20, 5)
    with st.expander("Metadata Filters"):
        col3, col4, col5 = st.columns(3)
        with col3:
            severities = st.multiselect("Severity", ["Low", "Medium", "High", "Critical"])
        with col4:
            try:
                at_resp = requests.get(f"{api_url}/api/metadata/attack-types", timeout=5)
                attack_types = at_resp.json().get("attack_types", [])
            except:
                attack_types = []
            attack_filter = st.multiselect("Attack Type", attack_types)
        with col5:
            try:
                a_resp = requests.get(f"{api_url}/api/metadata/assets", timeout=5)
                assets = a_resp.json().get("assets", [])
            except:
                assets = []
            asset_filter = st.multiselect("Asset", assets)
    if st.button("🔍 Search", type="primary"):
        if not query:
            st.warning("Please enter a query")
        else:
            with st.spinner("Searching..."):
                payload = {"query": query, "top_k": top_k}
                if severities:
                    payload["severity"] = severities
                if attack_filter:
                    payload["attack_type"] = attack_filter
                if asset_filter:
                    payload["asset"] = asset_filter[0]
                endpoint = f"{api_url}/api/search/hybrid"
                if search_type == "Semantic":
                    endpoint = f"{api_url}/api/search/semantic"
                resp = requests.post(endpoint, json=payload, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    results = data.get("results", [])
                    st.success(f"Found {len(results)} similar incidents")
                    for i, r in enumerate(results):
                        with st.container(border=True):
                            cols = st.columns([4, 1, 1])
                            with cols[0]:
                                st.markdown(f"**#{i+1} - {r.get('attack_type', 'Unknown')}** ({r.get('severity', 'N/A')})")
                                st.caption(f"{r.get('description', '')[:200]}...")
                            with cols[1]:
                                st.metric("Score", f"{r.get('similarity_score', 0):.2%}")
                                st.caption(r.get('asset_affected', ''))
                            with cols[2]:
                                st.caption(f"Protocol: {r.get('protocol', 'N/A')}")
                                st.caption(f"Resolved: {r.get('is_resolved', 'N/A')}")
                            with st.expander("View Mitigation Steps"):
                                st.info(r.get('mitigation_steps', 'No mitigation recorded'))
                else:
                    st.error(f"Error: {resp.text}")

# Tab 2: Agent Analysis
with tab2:
    st.header("🤖 Individual Agent Analysis")
    agent_type = st.selectbox("Select Agent", [
        "Threat Classification", "Mitigation Recommendation",
        "Incident Routing", "Threat Prediction"
    ])
    agent_query = st.text_area("Describe the incident:", height=100,
                               placeholder="Describe the security incident for analysis...",
                               key="agent_query")
    if st.button("🚀 Run Analysis", type="primary"):
        if not agent_query:
            st.warning("Please describe the incident")
        else:
            with st.spinner(f"Running {agent_type}..."):
                payload = {"query": agent_query, "top_k": 5}
                if agent_type == "Threat Classification":
                    resp = requests.post(f"{api_url}/api/agents/classify", json=payload, timeout=60)
                elif agent_type == "Mitigation Recommendation":
                    resp = requests.post(f"{api_url}/api/agents/mitigate", json=payload, timeout=60)
                elif agent_type == "Incident Routing":
                    resp = requests.post(f"{api_url}/api/agents/route", json=payload, timeout=60)
                elif agent_type == "Threat Prediction":
                    pred_payload = {"description": agent_query}
                    resp = requests.post(f"{api_url}/api/agents/predict", json=pred_payload, timeout=60)
                if resp.status_code == 200:
                    result = resp.json()
                    st.json(result)
                else:
                    st.error(f"Error: {resp.text}")

# Tab 3: Full Workflow
with tab3:
    st.header("⚡ Multi-Agent Workflow Analysis")
    st.markdown("""
    Runs the complete pipeline: **Hybrid Search → Classification → Mitigation → Routing → Prediction → LLM-as-Judge**
    """)
    wf_query = st.text_area("Describe the security incident:", height=100,
                            placeholder="Describe the incident in detail...",
                            key="wf_query")
    wf_filters = st.multiselect("Severity Filter", ["Low", "Medium", "High", "Critical"])
    if st.button("🚀 Run Full Analysis", type="primary"):
        if not wf_query:
            st.warning("Please describe the incident")
        else:
            with st.spinner("Running multi-agent analysis..."):
                payload = {"query": wf_query, "top_k": 5}
                if wf_filters:
                    payload["severity"] = wf_filters
                resp = requests.post(f"{api_url}/api/workflow/analyze", json=payload, timeout=120)
                if resp.status_code == 200:
                    data = resp.json()
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        st.metric("Similar Incidents", len(data.get("similar_incidents", [])))
                    with c2:
                        routing_data = data.get("routing", {}).get("data", {})
                        st.metric("Assigned Team", routing_data.get("assigned_team", "N/A"))
                    with c3:
                        st.metric("⏱️ Total Time", f"{data.get('total_execution_time_ms', 0):.0f}ms")
                    tabs = st.tabs(["Similar Incidents", "Classification", "Mitigation", "Routing", "Prediction", "Judge"])
                    with tabs[0]:
                        for i, inc in enumerate(data.get("similar_incidents", [])[:5]):
                            with st.expander(f"#{i+1}: {inc.get('attack_type', 'Unknown')} ({inc.get('severity', 'N/A')})"):
                                st.json(inc)
                    with tabs[1]:
                        st.json(data.get("classification", {}))
                    with tabs[2]:
                        st.json(data.get("mitigation", {}))
                    with tabs[3]:
                        st.json(data.get("routing", {}))
                    with tabs[4]:
                        st.json(data.get("prediction", {}))
                    with tabs[5]:
                        st.json(data.get("judge_evaluation", {}))
                else:
                    st.error(f"Error: {resp.text}")

# Tab 4: Report Incident
with tab4:
    st.header("📝 Report New Incident")
    st.markdown("Report a new incident and get instant analysis with recommendations.")
    with st.form("report_form"):
        col1, col2 = st.columns(2)
        with col1:
            src_ip = st.text_input("Source IP", placeholder="192.168.1.100")
            protocol = st.selectbox("Protocol", ["TCP", "UDP", "HTTP", "HTTPS", "ICMP", "DNS", "SSH"])
            attack_type = st.selectbox("Attack Type", [
                "", "DDoS", "Phishing", "Malware", "SQL Injection", "XSS",
                "Brute Force", "Ransomware", "Insider Threat", "Data Exfiltration",
                "Credential Stuffing", "Port Scanning", "Privilege Escalation"
            ])
        with col2:
            dst_ip = st.text_input("Destination IP", placeholder="10.0.0.50")
            severity = st.selectbox("Severity", ["", "Low", "Medium", "High", "Critical"])
            asset = st.text_input("Affected Asset", placeholder="e.g., Web Server 01")
        description = st.text_area("Incident Description", height=120,
                                   placeholder="Describe what happened, what indicators were observed...")
        submitted = st.form_submit_button("🚀 Analyze", type="primary")
        if submitted:
            if not src_ip or not dst_ip or not description:
                st.warning("Please fill in source IP, destination IP, and description")
            else:
                with st.spinner("Analyzing incident..."):
                    payload = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "source_ip": src_ip,
                        "destination_ip": dst_ip,
                        "protocol": protocol,
                        "description": description,
                        "attack_type": attack_type if attack_type else None,
                        "severity": severity if severity else None,
                        "asset_affected": asset if asset else None
                    }
                    resp = requests.post(f"{api_url}/api/incidents/report", json=payload, timeout=120)
                    if resp.status_code == 200:
                        data = resp.json()
                        st.success("Analysis complete!")
                        st.json(data)
                    else:
                        st.error(f"Error: {resp.text}")

# Tab 5: Feedback & Learning
with tab5:
    st.header("📋 Feedback & Continuous Learning")
    st.markdown("Track feedback and improvement suggestions from analysts.")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Feedback Submission")
        with st.form("feedback_form"):
            inc_id = st.number_input("Incident ID", min_value=0, step=1)
            helpful = st.checkbox("Was the recommendation helpful?")
            correct_sev = st.checkbox("Was severity correct?")
            correct_cls = st.checkbox("Was classification correct?")
            comment = st.text_area("Additional comments")
            analyst_action = st.text_input("What action did you take?")
            fb_submit = st.form_submit_button("Submit Feedback", type="primary")
            if fb_submit:
                payload = {
                    "incident_id": inc_id,
                    "helpful": helpful,
                    "correct_severity": correct_sev if correct_sev else None,
                    "correct_classification": correct_cls if correct_cls else None,
                    "comment": comment,
                    "analyst_action": analyst_action
                }
                try:
                    resp = requests.post(f"{api_url}/api/feedback", json=payload, timeout=10)
                    if resp.status_code == 200:
                        st.success("Feedback recorded - thank you!")
                except:
                    st.error("Failed to submit feedback")
    with col2:
        st.subheader("Improvement Suggestions")
        try:
            s_resp = requests.get(f"{api_url}/api/feedback/suggestions", timeout=10)
            suggestions = s_resp.json().get("suggestions", [])
            for s in suggestions:
                st.info(f"💡 {s}")
        except:
            st.caption("Connect to backend to see suggestions")
        st.subheader("Recent Query Log")
        try:
            stats = requests.get(f"{api_url}/api/feedback/stats", timeout=10).json()
            st.metric("Total Queries Analyzed", stats.get("total_queries", 0))
        except:
            pass

st.markdown("---")
st.caption("Cyber Incident Response Assistant v1.0 | Built with FastAPI + Streamlit + Local LLM")
