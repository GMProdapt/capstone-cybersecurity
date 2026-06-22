from typing import Dict
from backend.agents.base_agent import BaseAgent
from backend.config import settings


class ClassificationAgent(BaseAgent):
    def __init__(self):
        super().__init__("ThreatClassifier")

    def run(self, input_data: Dict) -> Dict:
        query = input_data.get("query", "")
        description = input_data.get("description", query)
        categories = ", ".join(settings.threat_categories)
        prompt = f"""You are a cybersecurity threat classification expert.
Classify the following incident into exactly one attack type and assign a severity level.

Available attack types: {categories}
Available severity levels: Low, Medium, High, Critical

Incident: {description}

Respond in this exact JSON format:
{{
  "attack_type": "<most specific match from available types>",
  "severity": "<Low|Medium|High|Critical>",
  "confidence": <0.0-1.0>,
  "reasoning": "<one sentence explanation>"
}}"""
        response = self.llm.generate(prompt, max_tokens=256)
        explanation = self._explain_classification(description, response)
        return {
            "raw_response": response,
            "explanation": explanation
        }

    def _explain_classification(self, incident: str, classification: str) -> str:
        prompt = f"""Given this security incident:
{incident}

And this classification:
{classification}

Explain in simple terms why this classification is appropriate, what indicators support it,
and what the potential impact could be. Keep it under 3 sentences."""
        return self.llm.generate(prompt, max_tokens=256)
