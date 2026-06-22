from typing import Dict, List
from backend.agents.base_agent import BaseAgent
import json


class MitigationAgent(BaseAgent):
    def __init__(self):
        super().__init__("MitigationRecommender")

    def run(self, input_data: Dict) -> Dict:
        incident = input_data.get("incident", {})
        similar_incidents = input_data.get("similar_incidents", [])

        similar_context = ""
        for i, inc in enumerate(similar_incidents[:3]):
            similar_context += f"\nSimilar Incident {i+1}:\n"
            similar_context += f"Attack: {inc.get('attack_type', 'Unknown')}\n"
            similar_context += f"Severity: {inc.get('severity', 'Unknown')}\n"
            similar_context += f"Description: {inc.get('description', '')}\n"
            similar_context += f"Mitigation that worked: {inc.get('mitigation_steps', '')}\n"
            similar_context += f"Resolved: {inc.get('is_resolved', 'Unknown')}\n"

        current_desc = incident.get("description", incident.get("query", ""))
        current_type = incident.get("attack_type", "Unknown")
        current_sev = incident.get("severity", "Unknown")

        prompt = f"""You are a cybersecurity incident response expert.

CURRENT INCIDENT:
- Attack Type: {current_type}
- Severity: {current_sev}
- Description: {current_desc}

SIMILAR PAST INCIDENTS WITH KNOWN MITIGATIONS:
{similar_context}

Based on the above, provide:
1. Top 3-5 recommended mitigation actions (ordered by priority)
2. Priority level (Immediate, High, Medium, Low)
3. Estimated response time
4. SHAP-style explanation of why each action is recommended

Respond in JSON format:
{{
  "recommended_actions": ["action1", "action2", ...],
  "priority": "<Immediate|High|Medium|Low>",
  "estimated_response_time": "<X minutes/hours>",
  "xai_explanation": "<explanation of recommendations>"
}}"""
        response = self.llm.generate(prompt, max_tokens=512)
        return {"response": response}
