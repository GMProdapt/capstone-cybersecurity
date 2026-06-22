import os
import sys
import logging
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional, List, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.models.schemas import (
    IncidentQuery, IncidentReport, FeedbackEntry,
    ThreatPredictionRequest
)
from backend.pipeline.data_ingestion import load_and_preprocess, get_incident_by_id
from backend.rag.embeddings import EmbeddingGenerator
from backend.rag.vector_store import FAISSVectorStore
from backend.rag.hybrid_search import WhooshKeywordIndex, HybridSearchEngine
from backend.agents.classification_agent import ClassificationAgent
from backend.agents.mitigation_agent import MitigationAgent
from backend.agents.routing_agent import RoutingAgent
from backend.agents.prediction_agent import PredictionAgent
from backend.agents.judge_agent import JudgeAgent
from backend.agents.feedback_learner import FeedbackLearner
from backend.agents.workflow_orchestrator import MultiAgentOrchestrator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global state
df: Optional[pd.DataFrame] = None
vector_store: Optional[FAISSVectorStore] = None
keyword_index: Optional[WhooshKeywordIndex] = None
search_engine: Optional[HybridSearchEngine] = None
embedder: Optional[EmbeddingGenerator] = None
classifier: Optional[ClassificationAgent] = None
mitigator: Optional[MitigationAgent] = None
router: Optional[RoutingAgent] = None
predictor: Optional[PredictionAgent] = None
judge: Optional[JudgeAgent] = None
feedback_learner: Optional[FeedbackLearner] = None
orchestrator: Optional[MultiAgentOrchestrator] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global df, vector_store, keyword_index, search_engine, embedder
    global classifier, mitigator, router, predictor, judge, feedback_learner, orchestrator
    logger.info("Starting Cyber Incident Response Assistant...")
    try:
        df = load_and_preprocess()
        embedder = EmbeddingGenerator()
        vector_store = FAISSVectorStore(embedder)
        vector_store.build_index(df)
        keyword_index = WhooshKeywordIndex()
        keyword_index.build_index(df)
        search_engine = HybridSearchEngine(vector_store, keyword_index, df)
        classifier = ClassificationAgent()
        mitigator = MitigationAgent()
        router = RoutingAgent()
        predictor = PredictionAgent()
        predictor.train(df)
        judge = JudgeAgent()
        feedback_learner = FeedbackLearner()
        orchestrator = MultiAgentOrchestrator()
        orchestrator.set_search_engine(search_engine)
        logger.info("All components initialized successfully")
    except Exception as e:
        logger.error(f"Initialization error: {e}")
    yield


app = FastAPI(
    title=settings.app_name,
    description="AI-Powered Cybersecurity Incident Response Assistant API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# === Health ===
@app.get("/api/health")
async def health():
    return {
        "status": "healthy",
        "incidents_loaded": len(df) if df is not None else 0,
        "llm_backend": settings.llm_backend
    }


# === Ingestion ===
@app.post("/api/pipeline/ingest")
async def ingest_data(filepath: Optional[str] = None):
    global df, vector_store, keyword_index, search_engine, predictor
    try:
        df = load_and_preprocess(filepath)
        embedder = EmbeddingGenerator()
        vector_store = FAISSVectorStore(embedder)
        vector_store.build_index(df)
        keyword_index = WhooshKeywordIndex()
        keyword_index.build_index(df)
        search_engine = HybridSearchEngine(vector_store, keyword_index, df)
        predictor.train(df)
        if orchestrator:
            orchestrator.set_search_engine(search_engine)
        return {"status": "success", "records": len(df)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# === Hybrid Search ===
@app.post("/api/search/hybrid")
async def hybrid_search(req: IncidentQuery):
    if search_engine is None:
        raise HTTPException(503, "Search engine not initialized")
    filters = {}
    if req.severity:
        filters['severity'] = req.severity
    if req.attack_type:
        filters['attack_type'] = req.attack_type
    if req.asset:
        filters['asset'] = req.asset
    results = search_engine.search(req.query, top_k=req.top_k, metadata_filters=filters)
    return {
        "query": req.query,
        "results": results,
        "total_found": len(results),
        "search_type": "hybrid"
    }


# === Semantic Search only ===
@app.post("/api/search/semantic")
async def semantic_search(req: IncidentQuery):
    if vector_store is None:
        raise HTTPException(503, "Vector store not initialized")
    filters = {}
    if req.severity:
        filters['severity'] = req.severity
    if req.attack_type:
        filters['attack_type'] = req.attack_type
    if req.asset:
        filters['asset'] = req.asset
    results = vector_store.semantic_search(
        req.query, top_k=req.top_k,
        metadata_filters=filters if filters else None
    )
    docs = []
    for doc_id, score in results:
        doc = vector_store.get_document(doc_id)
        if doc:
            doc['similarity_score'] = round(score, 4)
            docs.append(doc)
    return {"query": req.query, "results": docs, "total_found": len(docs), "search_type": "semantic"}


# === Classification ===
@app.post("/api/agents/classify")
async def classify_incident(req: IncidentQuery):
    if classifier is None:
        raise HTTPException(503, "Classifier not initialized")
    result = classifier.execute({"query": req.query, "description": req.query})
    return result


# === Mitigation ===
@app.post("/api/agents/mitigate")
async def recommend_mitigation(req: IncidentQuery):
    if mitigator is None or search_engine is None:
        raise HTTPException(503, "Mitigator or search engine not initialized")
    similar = search_engine.search(req.query, top_k=req.top_k or 3)
    result = mitigator.execute({
        "incident": {"query": req.query, "description": req.query},
        "similar_incidents": similar
    })
    return result


# === Routing ===
@app.post("/api/agents/route")
async def route_incident(req: IncidentQuery):
    if router is None or classifier is None:
        raise HTTPException(503, "Router or classifier not initialized")
    class_result = classifier.execute({"query": req.query, "description": req.query})
    class_data = class_result.get("data", {})
    import json, re
    parsed = {"attack_type": "Unknown", "severity": "Medium"}
    try:
        jm = re.search(r'\{.*\}', class_data.get("raw_response", "{}"), re.DOTALL)
        if jm:
            parsed = json.loads(jm.group())
    except:
        pass
    result = router.execute({
        "attack_type": parsed.get("attack_type", "Unknown"),
        "severity": parsed.get("severity", "Medium"),
        "description": req.query
    })
    return result


# === Prediction ===
@app.post("/api/agents/predict")
async def predict_threat(req: ThreatPredictionRequest):
    if predictor is None:
        raise HTTPException(503, "Predictor not initialized")
    result = predictor.execute(req.model_dump())
    return result


# === Full Orchestrated Workflow ===
@app.post("/api/workflow/analyze")
async def full_analysis(req: IncidentQuery):
    if orchestrator is None:
        raise HTTPException(503, "Orchestrator not initialized")
    filters = {}
    if req.severity:
        filters['severity'] = req.severity
    if req.attack_type:
        filters['attack_type'] = req.attack_type
    if req.asset:
        filters['asset'] = req.asset
    result = orchestrator.process_incident(
        query=req.query,
        metadata_filters=filters if filters else None,
        top_k=req.top_k,
        run_judge=True
    )
    return result


# === Feedback ===
@app.post("/api/feedback")
async def submit_feedback(feedback: FeedbackEntry):
    if feedback_learner is None:
        raise HTTPException(503, "Feedback learner not initialized")
    feedback_learner.record_feedback(feedback.model_dump())
    return {"status": "recorded"}


@app.get("/api/feedback/stats")
async def feedback_stats():
    if feedback_learner is None:
        raise HTTPException(503, "Feedback learner not initialized")
    return feedback_learner.get_feedback_stats()


@app.get("/api/feedback/suggestions")
async def feedback_suggestions():
    if feedback_learner is None:
        raise HTTPException(503, "Feedback learner not initialized")
    return {"suggestions": feedback_learner.get_improvement_suggestions()}


# === Metadata ===
@app.get("/api/metadata/attack-types")
async def attack_types():
    if df is None:
        return {"attack_types": settings.threat_categories}
    return {"attack_types": sorted(df['attack_type'].unique().tolist())}


@app.get("/api/metadata/assets")
async def assets():
    if df is None:
        return {"assets": []}
    return {"assets": sorted(df['asset_affected'].unique().tolist())}


@app.get("/api/metadata/incident/{incident_id}")
async def get_incident(incident_id: int):
    if df is None or vector_store is None:
        raise HTTPException(503, "Data not loaded")
    doc = vector_store.get_document(incident_id)
    if doc is None:
        raise HTTPException(404, "Incident not found")
    return doc


# === Report Incident ===
@app.post("/api/incidents/report")
async def report_incident(report: IncidentReport):
    if orchestrator is None:
        raise HTTPException(503, "Orchestrator not initialized")
    query = f"{report.attack_type or 'Unknown'} attack from {report.source_ip} to {report.destination_ip} " \
            f"using {report.protocol}. {report.description}"
    filters = {}
    if report.attack_type:
        filters['attack_type'] = [report.attack_type]
    if report.severity:
        filters['severity'] = [report.severity]
    if report.asset_affected:
        filters['asset'] = report.asset_affected
    result = orchestrator.process_incident(query, metadata_filters=filters if filters else None, run_judge=True)
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app:app", host="0.0.0.0", port=8000, reload=True)
