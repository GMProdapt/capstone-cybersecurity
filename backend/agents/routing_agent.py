from typing import Dict
from backend.agents.base_agent import BaseAgent
from backend.config import settings


class RoutingAgent(BaseAgent):
    def __init__(self):
        super().__init__("IncidentRouter")

    def run(self, input_data: Dict) -> Dict:
        attack_type = input_data.get("attack_type", "Unknown")
        severity = input_data.get("severity", "Medium")
        description = input_data.get("description", "")

        assigned_team = self._assign_team(attack_type)
        priority_score = self._calculate_priority(severity, attack_type)
        sla_minutes = self._get_sla(severity)
        escalation = severity in ["Critical", "High"] and priority_score >= 8

        prompt = f"""As a security operations routing expert, explain why this incident is being routed to {assigned_team}.

Incident: {description}
Attack Type: {attack_type}
Severity: {severity}
Priority Score: {priority_score}/10
SLA: {sla_minutes} minutes
Escalation needed: {escalation}

Provide reasoning in one sentence."""
        reasoning = self.llm.generate(prompt, max_tokens=128)

        return {
            "assigned_team": assigned_team,
            "priority_score": priority_score,
            "sla_minutes": sla_minutes,
            "escalation": escalation,
            "reasoning": reasoning
        }

    def _assign_team(self, attack_type: str) -> str:
        for team, attacks in settings.response_teams.items():
            for a in attacks:
                if a.lower() in attack_type.lower() or attack_type.lower() in a.lower():
                    return team
        return "SOC"

    def _calculate_priority(self, severity: str, attack_type: str) -> int:
        sev_scores = {"Critical": 10, "High": 8, "Medium": 5, "Low": 2}
        base = sev_scores.get(severity, 5)
        critical_types = {"Ransomware", "Zero-Day Exploit", "Data Exfiltration",
                          "Privilege Escalation", "Insider Threat"}
        if attack_type in critical_types:
            base = min(10, base + 2)
        return base

    def _get_sla(self, severity: str) -> int:
        return {"Critical": 15, "High": 30, "Medium": 60, "Low": 240}.get(severity, 60)
