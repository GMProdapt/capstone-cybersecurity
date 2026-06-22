from typing import Dict
from backend.agents.base_agent import BaseAgent


class JudgeAgent(BaseAgent):
    def __init__(self):
        super().__init__("LLMJudge")

    def run(self, input_data: Dict) -> Dict:
        query = input_data.get("query", "")
        classification = input_data.get("classification", {})
        mitigation = input_data.get("mitigation", {})
        routing = input_data.get("routing", {})

        prompt = f"""You are an impartial LLM-as-Judge evaluating a cybersecurity incident response.

INCIDENT QUERY: {query}

CLASSIFICATION RESULT:
- Attack Type: {classification.get('attack_type', 'N/A')}
- Severity: {classification.get('severity', 'N/A')}
- Confidence: {classification.get('confidence', 'N/A')}
- Reasoning: {classification.get('reasoning', 'N/A')}

MITIGATION RECOMMENDATION:
{mitigation.get('response', 'N/A')}

ROUTING DECISION:
{str(routing)[:500]}

Evaluate the quality of this response on a scale of 1-10 considering:
1. Accuracy of classification (is the attack type correct?)
2. Appropriateness of severity assignment
3. Quality and actionability of mitigation steps
4. Correctness of team routing
5. Overall helpfulness to a security analyst

Respond in JSON format:
{{
  "score": <1-10>,
  "verdict": "<pass|needs_improvement|fail>",
  "reasoning": "<detailed evaluation>",
  "suggestions": ["<improvement1>", "<improvement2>"]
}}"""
        response = self.llm.generate(prompt, max_tokens=512)
        return {"evaluation": response}
