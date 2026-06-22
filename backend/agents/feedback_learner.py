import json
import os
import sqlite3
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional
from backend.config import settings
import logging

logger = logging.getLogger(__name__)


class FeedbackLearner:
    def __init__(self):
        self.db_path = settings.feedback_db_path
        self._init_db()

    def _init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER,
                helpful INTEGER,
                correct_severity INTEGER,
                correct_classification INTEGER,
                comment TEXT,
                analyst_action TEXT,
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS query_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT,
                attack_type TEXT,
                severity TEXT,
                recommended_actions TEXT,
                agent_used TEXT,
                feedback_score REAL,
                created_at TEXT
            )
        """)
        conn.commit()
        conn.close()

    def record_feedback(self, feedback: Dict) -> None:
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            """INSERT INTO feedback (incident_id, helpful, correct_severity,
               correct_classification, comment, analyst_action, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                feedback.get('incident_id', 0),
                1 if feedback.get('helpful') else 0,
                1 if feedback.get('correct_severity') else 0 if feedback.get('correct_severity') is not None else None,
                1 if feedback.get('correct_classification') else 0 if feedback.get('correct_classification') is not None else None,
                feedback.get('comment', ''),
                feedback.get('analyst_action', ''),
                datetime.now().isoformat()
            )
        )
        conn.commit()
        conn.close()
        logger.info(f"Feedback recorded for incident {feedback.get('incident_id')}")

    def record_query(self, query: str, attack_type: str, severity: str,
                     actions: List[str], agent: str) -> None:
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            """INSERT INTO query_log (query, attack_type, severity,
               recommended_actions, agent_used, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (query, attack_type, severity, json.dumps(actions), agent, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()

    def get_feedback_stats(self) -> Dict:
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql("SELECT * FROM feedback", conn)
        conn.close()
        if len(df) == 0:
            return {"total_feedback": 0, "helpful_percentage": 0, "total_queries": 0}
        total = len(df)
        helpful_count = df['helpful'].sum()
        conn2 = sqlite3.connect(self.db_path)
        query_count = pd.read_sql("SELECT COUNT(*) as cnt FROM query_log", conn2)['cnt'].iloc[0]
        conn2.close()
        return {
            "total_feedback": total,
            "helpful_percentage": round(float(helpful_count / total * 100), 1),
            "total_queries": int(query_count)
        }

    def get_improvement_suggestions(self) -> List[str]:
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql("SELECT * FROM feedback WHERE helpful = 0", conn)
        conn.close()
        suggestions = []
        if len(df) > 0:
            suggestions.append(f"{len(df)} analysts found recommendations unhelpful - review response quality")
            if df['correct_classification'].sum() < len(df) / 2:
                suggestions.append("Classification accuracy needs improvement")
        return suggestions or ["No improvement areas detected - all feedback positive"]
