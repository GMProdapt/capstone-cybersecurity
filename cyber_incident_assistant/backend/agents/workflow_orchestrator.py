import time
from typing import Dict, List, Optional
from backend.agents.classification_agent import ClassificationAgent
from backend.agents.mitigation_agent import MitigationAgent
from backend.agents.routing_agent import RoutingAgent
from backend.agents.prediction_agent import PredictionAgent
from backend.agents.judge_agent import JudgeAgent
from backend.agents.feedback_learner import FeedbackLearner
from backend.rag.hybrid_search import HybridSearchEngine
import logging

logger = logging.getLogger(__name__)


class MultiAgentOrchestrator:
    def __init__(self):
        self.classifier = ClassificationAgent()
        self.mitigator = MitigationAgent()
        self.router = RoutingAgent()
        self.predictor = PredictionAgent()
        self.judge = JudgeAgent()
        self.feedback = FeedbackLearner()
        self.search_engine: Optional[HybridSearchEngine] = None

    def set_search_engine(self, search_engine: HybridSearchEngine):
        self.search_engine = search_engine

    def process_incident(self, query: str, metadata_filters: Optional[Dict] = None,
                         top_k: int = 5, run_judge: bool = False) -> Dict:
        results = {}
        start = time.time()

        # Step 1: Retrieve similar incidents (RAG)
        similar = []
        if self.search_engine:
            similar = self.search_engine.search(
                query=query,
                top_k=top_k,
                metadata_filters=metadata_filters
            )
        results["similar_incidents"] = similar

        # Step 2: Classify threat
        class_result = self.classifier.execute({
            "query": query,
            "description": query
        })
        results["classification"] = class_result

        # Step 3: Get mitigation recommendations
        class_data = class_result.get("data", {})
        parsed_class = self._parse_classification(class_data.get("raw_response", "{}"))
        mit_result = self.mitigator.execute({
            "incident": {
                "query": query,
                "attack_type": parsed_class.get("attack_type", "Unknown"),
                "severity": parsed_class.get("severity", "Medium"),
                "description": query
            },
            "similar_incidents": similar
        })
        results["mitigation"] = mit_result

        # Step 4: Route incident
        route_result = self.router.execute({
            "attack_type": parsed_class.get("attack_type", "Unknown"),
            "severity": parsed_class.get("severity", "Medium"),
            "description": query
        })
        results["routing"] = route_result

        # Step 5: Predict (if model is trained)
        pred_result = self.predictor.execute({
            "attack_type": parsed_class.get("attack_type", "Unknown"),
            "description": query
        })
        results["prediction"] = pred_result

        # Step 6: LLM-as-Judge evaluation
        if run_judge:
            judge_result = self.judge.execute({
                "query": query,
                "classification": parsed_class,
                "mitigation": mit_result.get("data", {}),
                "routing": route_result.get("data", {})
            })
            results["judge_evaluation"] = judge_result

        # Record query for feedback learning
        actions = self._extract_actions(mit_result)
        self.feedback.record_query(
            query=query,
            attack_type=parsed_class.get("attack_type", "Unknown"),
            severity=parsed_class.get("severity", "Medium"),
            actions=actions,
            agent="orchestrator"
        )

        total_time = (time.time() - start) * 1000
        results["total_execution_time_ms"] = round(total_time, 2)
        return results

    def _parse_classification(self, raw: str) -> Dict:
        import json
        import re
        try:
            json_match = re.search(r'\{.*\}', raw, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        return {"attack_type": "Unknown", "severity": "Medium", "confidence": 0.5}

    def _extract_actions(self, mit_result: Dict) -> List[str]:
        try:
            import json, re
            raw = mit_result.get("data", {}).get("response", "{}")
            json_match = re.search(r'\{.*\}', raw, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
                return parsed.get("recommended_actions", [])
        except:
            pass
        return []
