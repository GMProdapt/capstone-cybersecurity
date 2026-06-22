import os
from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    # App
    app_name: str = "Cyber Incident Response Assistant"
    debug: bool = True

    # Paths
    data_dir: str = str(BASE_DIR / "data")
    vector_store_dir: str = str(BASE_DIR / "data" / "vector_store")
    whoosh_index_dir: str = str(BASE_DIR / "data" / "whoosh_index")
    feedback_db_path: str = str(BASE_DIR / "data" / "feedback.db")

    # Embedding model (free, local)
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"

    # LLM backend: "local" or "groq"
    llm_backend: str = os.getenv("LLM_BACKEND", "local")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = "llama3-70b-8192"

    # Local LLM model (used when llm_backend="local")
    local_llm_model_name: str = "microsoft/phi-2"  # Small, runs on CPU

    # RAG
    chunk_size: int = 512
    top_k_hybrid: int = 10
    top_k_semantic: int = 5
    similarity_threshold: float = 0.5
    hybrid_weight_semantic: float = 0.7
    hybrid_weight_keyword: float = 0.3

    # Threat classification
    threat_categories: list = ["DDoS", "Phishing", "Malware", "SQL Injection", "XSS",
                                "Brute Force", "Man-in-the-Middle", "Ransomware",
                                "Insider Threat", "Zero-Day Exploit", "Data Exfiltration",
                                "Credential Stuffing", "DNS Spoofing", "Port Scanning",
                                "Privilege Escalation", "Session Hijacking", "API Abuse",
                                "Network Sniffing", "Amplification Attack", "CSRF"]

    severity_levels: list = ["Low", "Medium", "High", "Critical"]

    # Routing
    response_teams: dict = {
        "SOC": ["DDoS", "Port Scanning", "Network Sniffing", "Ping Sweep", "Amplification Attack"],
        "Incident Response": ["Ransomware", "Malware Infection", "Zero-Day Exploit", "Data Exfiltration"],
        "Application Security": ["SQL Injection", "XSS", "CSRF", "API Abuse", "Session Hijacking"],
        "Identity & Access": ["Brute Force", "Credential Stuffing", "Privilege Escalation", "Insider Threat"],
        "Email Security": ["Phishing", "DNS Spoofing"],
        "Network Security": ["Man-in-the-Middle", "DNS Spoofing", "Amplification Attack"]
    }

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
