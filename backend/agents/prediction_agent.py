from typing import Dict
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import pandas as pd
from backend.agents.base_agent import BaseAgent
from backend.config import settings


class PredictionAgent(BaseAgent):
    def __init__(self):
        super().__init__("ThreatPredictor")
        self.classifier = RandomForestClassifier(n_estimators=100, random_state=42)
        self.severity_clf = RandomForestClassifier(n_estimators=100, random_state=42)
        self._trained = False
        self._feature_names = []
        self._label_encoders = {}

    def train(self, df: pd.DataFrame) -> None:
        features = self._extract_features(df)
        self._feature_names = features.columns.tolist()
        labels = (df['label'] == 'attack').astype(int)

        sev_le = LabelEncoder()
        severity_labels = sev_le.fit_transform(df['severity'])
        self._label_encoders['severity'] = sev_le

        self.classifier.fit(features, labels)
        self.severity_clf.fit(features, severity_labels)
        self._trained = True

    def _extract_features(self, df: pd.DataFrame) -> pd.DataFrame:
        proto_le = LabelEncoder()
        attack_le = LabelEncoder()
        asset_le = LabelEncoder()

        features = pd.DataFrame()
        features['protocol_encoded'] = proto_le.fit_transform(df['protocol'].fillna('Unknown'))
        features['attack_encoded'] = attack_le.fit_transform(df['attack_type'].fillna('Unknown'))
        features['asset_encoded'] = asset_le.fit_transform(df['asset_affected'].fillna('Unknown'))
        features['response_time'] = df['response_time_minutes'].fillna(0)
        features['is_resolved_int'] = (df['is_resolved'] == 'Yes').astype(int)

        self._label_encoders['protocol'] = proto_le
        self._label_encoders['attack'] = attack_le
        self._label_encoders['asset'] = asset_le
        return features

    def _predict_single(self, input_data: Dict) -> Dict:
        features = pd.DataFrame([{
            'protocol_encoded': self._label_encoders['protocol'].transform(
                [input_data.get('protocol', 'TCP')])[0],
            'attack_encoded': self._label_encoders['attack'].transform(
                [input_data.get('attack_type', 'Unknown')])[0],
            'asset_encoded': self._label_encoders['asset'].transform(
                [input_data.get('asset_affected', 'Unknown')])[0],
            'response_time': float(input_data.get('response_time_minutes', 0)),
            'is_resolved_int': 0
        }])

        label_pred = self.classifier.predict(features)[0]
        label_proba = self.classifier.predict_proba(features)[0]
        sev_pred = self.severity_clf.predict(features)[0]
        sev_proba = self.severity_clf.predict_proba(features)[0]

        sev_label = self._label_encoders['severity'].inverse_transform([sev_pred])[0]
        confidence = float(max(label_proba))

        feature_importance = {}
        for name, imp in zip(self._feature_names, self.classifier.feature_importances_):
            feature_importance[name] = float(imp)

        return {
            "predicted_label": "attack" if label_pred == 1 else "benign",
            "predicted_severity": sev_label,
            "confidence": round(confidence, 4),
            "top_features": sorted(
                [{"feature": k, "importance": v} for k, v in feature_importance.items()],
                key=lambda x: x["importance"], reverse=True
            )[:5],
            "xai_explanation": self._generate_xai(feature_importance, label_pred, confidence)
        }

    def _generate_xai(self, importance: Dict, prediction: int, confidence: float) -> str:
        top = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:3]
        features_str = ", ".join([f"{f} ({v:.2%})" for f, v in top])
        return f"Prediction confidence: {confidence:.1%}. " \
               f"Top contributing features: {features_str}. " \
               f"This model uses Random Forest with SHAP-style feature importance analysis."

    def run(self, input_data: Dict) -> Dict:
        if not self._trained:
            return {"error": "Model not trained. Call /api/pipeline/ingest first."}
        return self._predict_single(input_data)
