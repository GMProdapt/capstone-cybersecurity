import re
import pandas as pd
from typing import List, Dict


def clean_text(text: str) -> str:
    text = str(text).lower().strip()
    text = re.sub(r'http\S+', '[URL]', text)
    text = re.sub(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', '[IP]', text)
    text = re.sub(r'[^\w\s\[\]]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def create_incident_text(row: Dict) -> str:
    return f"Attack: {row.get('attack_type', 'Unknown')}. " \
           f"Severity: {row.get('severity', 'Unknown')}. " \
           f"Protocol: {row.get('protocol', 'Unknown')}. " \
           f"Asset: {row.get('asset_affected', 'Unknown')}. " \
           f"Description: {row.get('description', '')}. " \
           f"Mitigation: {row.get('mitigation_steps', '')}."


def preprocess_dataset(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    required = ['timestamp', 'source_ip', 'destination_ip', 'protocol',
                'attack_type', 'severity', 'label', 'asset_affected',
                'description', 'mitigation_steps']
    for col in required:
        if col not in df.columns:
            df[col] = "Unknown"
    df['description_clean'] = df['description'].apply(clean_text)
    df['text_for_search'] = df.apply(create_incident_text, axis=1)
    df['attack_type'] = df['attack_type'].fillna('Unknown')
    df['severity'] = df['severity'].fillna('Medium')
    df['is_resolved'] = df.get('is_resolved', 'Yes').fillna('Yes')
    df['response_time_minutes'] = pd.to_numeric(
        df.get('response_time_minutes', 0), errors='coerce'
    ).fillna(0).astype(int)
    df['id'] = df.index.tolist() if 'id' not in df.columns else df['id']
    return df


def filter_by_metadata(df: pd.DataFrame, severity: List[str] = None,
                       attack_type: List[str] = None, asset: str = None) -> pd.DataFrame:
    if severity:
        df = df[df['severity'].isin(severity)]
    if attack_type:
        df = df[df['attack_type'].str.lower().isin([a.lower() for a in attack_type])]
    if asset:
        df = df[df['asset_affected'].str.contains(asset, case=False, na=False)]
    return df
