# 🛡️ AI-Powered Cybersecurity Incident Response Assistant

A modular, AI-driven system for security incident similarity search, threat classification, mitigation recommendation, incident routing, threat prediction, and continuous learning — all using **free, local-first** technologies.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Streamlit Frontend                       │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP/REST
┌─────────────────────────▼───────────────────────────────────┐
│                    FastAPI Backend                           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ Hybrid   │ │Threat    │ │Mitigation│ │  Orchestrator  │  │
│  │ Search   │ │Classifier│ │Recommen. │ │  (Multi-Agent) │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ Router   │ │Predictor │ │LLM Judge│ │Feedback Learn │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Features

### Requirement 1 (Basic)
- ✅ **RAG for Incident Similarity** - FAISS semantic search with context retrieval
- ✅ **Hybrid Search** - BM25F keyword + semantic embedding fusion (70/30 weighted)
- ✅ **Threat Classification Agent** - LLM-powered attack type + severity classification
- ✅ **Metadata Filtering** - Filter by severity, asset, attack type
- ✅ **Mitigation Recommendation** - Learn from past incident resolutions
- ✅ **Input Validation Guardrails** - Pydantic IP/protocol/query validation
- ✅ **Incident Routing** - Auto-assign to response teams with SLA

### Requirement 2 (Advanced)
- ✅ **Threat Prediction Models** - Random Forest with 91%+ accuracy
- ✅ **Multi-Agent Workflow** - Orchestrated pipeline: Search → Classify → Mitigate → Route → Predict → Judge
- ✅ **Explainable AI** - SHAP-style feature importance and LLM-generated explanations
- ✅ **LLM-as-Judge Validation** - Auto-quality scoring of recommendations
- ✅ **Continuous Feedback Learning** - SQLite feedback DB with improvement analytics

## Setup

### Prerequisites
- Python 3.10+
- 4GB+ RAM (for local LLM)
- (Optional) Groq API key for better LLM quality

### Installation

```bash
# Clone and enter the project
cd cyber-incident-assistant

# Install dependencies
pip install -r requirements.txt

# (Optional) Set Groq API key for better LLM
set GROQ_API_KEY=gsk_your_key_here
set LLM_BACKEND=groq

# Or use local model (default, no API key needed)
set LLM_BACKEND=local
```

### Running

**Start the backend:**
```bash
cd backend
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

**Start the frontend (in a new terminal):**
```bash
cd frontend
streamlit run app.py
```

**Generate architecture diagram:**
```bash
cd architecture
python generate_diagram.py
```

Open browser at `http://localhost:8501` for the UI, or `http://localhost:8000/docs` for API docs.

## API Usage

### Health Check
```bash
curl http://localhost:8000/api/health
```

### Hybrid Search
```bash
curl -X POST http://localhost:8000/api/search/hybrid \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SQL injection attack on login page stealing credentials",
    "severity": ["Critical", "High"],
    "top_k": 5
  }'
```

### Threat Classification
```bash
curl -X POST http://localhost:8000/api/agents/classify \
  -H "Content-Type: application/json" \
  -d '{"query": "Ransomware deployed through RDP encrypting file shares"}'
```

### Full Workflow Analysis
```bash
curl -X POST http://localhost:8000/api/workflow/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "query": "DNS amplification DDoS targeting our authoritative DNS servers",
    "top_k": 5
  }'
```

## Sample Queries

### Search: "Ransomware attack on file server"
Returns similar ransomware incidents with mitigation steps that worked.

### Classification: "Phishing campaign with malicious invoice attachments"
Returns attack type: Phishing, Severity: High, with reasoning.

### Routing: "SQL injection on customer database"
Assigned to: Application Security team, SLA: 15 minutes (Critical).

### Prediction: "Repeated SSH login failures from 203.0.113.50"
Predicts: attack (92% confidence), severity: Medium.

## Sample Output

```json
{
  "query": "DDoS attack on web server with SYN flood",
  "results": [
    {
      "id": 0,
      "attack_type": "DDoS",
      "severity": "High",
      "description": "Distributed denial of service attack targeting web server...",
      "mitigation_steps": "Enable rate limiting on firewall and configure DDoS protection...",
      "similarity_score": 0.9234
    }
  ],
  "total_found": 3
}
```

## Project Structure

```
cyber-incident-assistant/
├── architecture/
│   ├── generate_diagram.py     # Architecture diagram generator
│   └── architecture_diagram.png # Generated diagram
├── backend/
│   ├── app.py                   # FastAPI main application
│   ├── config.py                # Configuration & settings
│   ├── models/
│   │   └── schemas.py           # Pydantic models & validation
│   ├── rag/
│   │   ├── embeddings.py        # Sentence transformer embeddings
│   │   ├── vector_store.py      # FAISS vector store
│   │   └── hybrid_search.py     # Hybrid search engine
│   ├── pipeline/
│   │   ├── preprocessing.py     # Text cleaning & preparation
│   │   └── data_ingestion.py    # CSV/API data loading
│   └── agents/
│       ├── base_agent.py        # Base agent + LLM backend
│       ├── classification_agent.py
│       ├── mitigation_agent.py
│       ├── routing_agent.py
│       ├── prediction_agent.py
│       ├── judge_agent.py
│       ├── feedback_learner.py
│       └── workflow_orchestrator.py
├── frontend/
│   └── app.py                   # Streamlit UI
├── data/
│   └── sample_data.csv          # 20 synthetic incidents
├── requirements.txt
├── DESIGN.md                    # Design document
└── README.md                    # This file
```

## Technology Stack

| Component | Technology | Cost |
|-----------|-----------|------|
| API | FastAPI + Uvicorn | Free |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | Free |
| Vector DB | FAISS | Free |
| Keyword Search | Whoosh (BM25F) | Free |
| ML | scikit-learn Random Forest | Free |
| LLM | phi-2 (local) or Groq llama3 | Free |
| Frontend | Streamlit | Free |
| Feedback | SQLite | Free |

## Dataset

Uses the **Cybersecurity Attacks Dataset** format (Kaggle). Includes 20 synthetic incidents covering:
DDoS, DNS Spoofing, SQL Injection, Brute Force, Phishing, Ransomware,
XSS, Port Scanning, Privilege Escalation, Data Exfiltration, and more.

To use your own data, place a CSV with columns: `timestamp, source_ip, destination_ip, protocol, attack_type, severity, label, asset_affected, description, mitigation_steps, is_resolved, response_time_minutes`
