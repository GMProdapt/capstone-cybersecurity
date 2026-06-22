import os
import pandas as pd
from typing import List, Dict, Optional
from backend.config import settings
from backend.pipeline.preprocessing import preprocess_dataset
import logging

logger = logging.getLogger(__name__)


def load_csv_data(filepath: Optional[str] = None) -> pd.DataFrame:
    if filepath is None:
        filepath = os.path.join(settings.data_dir, "sample_data.csv")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Data file not found: {filepath}")
    df = pd.read_csv(filepath)
    logger.info(f"Loaded {len(df)} records from {filepath}")
    return df


def load_and_preprocess(filepath: Optional[str] = None) -> pd.DataFrame:
    df = load_csv_data(filepath)
    df = preprocess_dataset(df)
    return df


def get_incident_by_id(df: pd.DataFrame, incident_id: int) -> Optional[Dict]:
    matches = df[df['id'] == incident_id]
    if len(matches) == 0:
        return None
    return matches.iloc[0].to_dict()


def get_all_attack_types(df: pd.DataFrame) -> List[str]:
    return sorted(df['attack_type'].unique().tolist())


def get_all_assets(df: pd.DataFrame) -> List[str]:
    return sorted(df['asset_affected'].unique().tolist())
