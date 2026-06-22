from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
import ipaddress
import re


class IncidentQuery(BaseModel):
    query: str = Field(..., min_length=3, max_length=2000,
                       description="Natural language description of the security incident")
    severity: Optional[List[str]] = Field(None, description="Filter by severity levels")
    attack_type: Optional[List[str]] = Field(None, description="Filter by attack types")
    asset: Optional[str] = Field(None, description="Filter by affected asset")
    top_k: int = Field(default=5, ge=1, le=50, description="Number of results to return")

    @field_validator("query")
    @classmethod
    def validate_query(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Query cannot be empty")
        if len(v) > 2000:
            raise ValueError("Query too long (max 2000 characters)")
        dangerous = re.search(r'[<>\'";]', v)
        if dangerous:
            raise ValueError("Query contains invalid characters")
        return v

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, v):
        if v:
            allowed = {"Low", "Medium", "High", "Critical"}
            for s in v:
                if s not in allowed:
                    raise ValueError(f"Invalid severity: {s}. Must be one of {allowed}")
        return v


class IncidentReport(BaseModel):
    timestamp: str = Field(..., description="Incident timestamp (YYYY-MM-DD HH:MM:SS)")
    source_ip: str = Field(..., description="Source IP address")
    destination_ip: str = Field(..., description="Destination IP address")
    protocol: str = Field(..., description="Network protocol")
    description: str = Field(..., min_length=10, max_length=5000,
                             description="Incident description")
    attack_type: Optional[str] = None
    severity: Optional[str] = None
    asset_affected: Optional[str] = None

    @field_validator("source_ip", "destination_ip")
    @classmethod
    def validate_ip(cls, v):
        try:
            ipaddress.ip_address(v)
        except ValueError:
            raise ValueError(f"Invalid IP address: {v}")
        return v

    @field_validator("protocol")
    @classmethod
    def validate_protocol(cls, v):
        allowed = {"TCP", "UDP", "ICMP", "HTTP", "HTTPS", "DNS", "DHCP", "ARP", "ICMPv6", "SSH"}
        if v.upper() not in allowed:
            raise ValueError(f"Protocol {v} not recognized")
        return v.upper()

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, v):
        try:
            datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            raise ValueError("Timestamp must be in YYYY-MM-DD HH:MM:SS format")
        return v


class FeedbackEntry(BaseModel):
    incident_id: int = Field(..., ge=0)
    helpful: bool = Field(..., description="Whether the recommendation was helpful")
    correct_severity: Optional[bool] = None
    correct_classification: Optional[bool] = None
    comment: Optional[str] = Field(None, max_length=2000)
    analyst_action: Optional[str] = Field(None, description="What action analyst actually took")


class ThreatPredictionRequest(BaseModel):
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    protocol: Optional[str] = None
    attack_type: Optional[str] = None
    description: str = Field(..., min_length=10)


class SimilaritySearchResult(BaseModel):
    id: int
    timestamp: str
    source_ip: str
    destination_ip: str
    protocol: str
    attack_type: str
    severity: str
    label: str
    asset_affected: str
    description: str
    mitigation_steps: str
    is_resolved: str
    response_time_minutes: int
    similarity_score: float


class HybridSearchResponse(BaseModel):
    query: str
    results: List[SimilaritySearchResult]
    total_found: int
    search_type: str = "hybrid"


class ClassificationResult(BaseModel):
    attack_type: str
    severity: str
    confidence: float
    explanation: str
    reasoning: str


class MitigationResponse(BaseModel):
    incident_id: int
    similar_incident: SimilaritySearchResult
    recommended_actions: List[str]
    priority: str
    estimated_response_time: str
    xai_explanation: Optional[str] = None


class RoutingResult(BaseModel):
    incident_id: int
    attack_type: str
    severity: str
    assigned_team: str
    priority_score: int
    sla_minutes: int
    escalation: bool
    reasoning: str


class PredictionResult(BaseModel):
    predicted_label: str
    predicted_severity: str
    confidence: float
    top_features: List[Dict[str, float]]
    xai_explanation: str


class JudgeEvaluation(BaseModel):
    score: float
    verdict: str
    reasoning: str
    suggestions: List[str]


class AgentResponse(BaseModel):
    status: str
    data: Any
    agent_name: str
    execution_time_ms: float
