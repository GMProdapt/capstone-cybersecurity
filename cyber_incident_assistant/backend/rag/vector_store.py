import os
import pickle
import numpy as np
import pandas as pd
import faiss
from typing import List, Dict, Optional, Tuple
from backend.config import settings
from backend.rag.embeddings import EmbeddingGenerator
from backend.pipeline.preprocessing import filter_by_metadata
import logging

logger = logging.getLogger(__name__)


class FAISSVectorStore:
    def __init__(self, embedding_generator: EmbeddingGenerator):
        self.embedder = embedding_generator
        self.index: Optional[faiss.Index] = None
        self.df: Optional[pd.DataFrame] = None
        self.id_map: List[int] = []

    def build_index(self, df: pd.DataFrame) -> None:
        self.df = df.reset_index(drop=True)
        texts = df['text_for_search'].tolist()
        logger.info(f"Generating embeddings for {len(texts)} documents...")
        embeddings = self.embedder.encode(texts)
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)
        self.index.add(embeddings.astype(np.float32))
        self.id_map = df['id'].tolist() if 'id' in df.columns else list(range(len(df)))
        logger.info(f"Built FAISS index with {self.index.ntotal} vectors")

    def save(self, path: Optional[str] = None) -> None:
        path = path or settings.vector_store_dir
        os.makedirs(path, exist_ok=True)
        faiss.write_index(self.index, os.path.join(path, "index.faiss"))
        with open(os.path.join(path, "id_map.pkl"), "wb") as f:
            pickle.dump(self.id_map, f)
        if self.df is not None:
            self.df.to_pickle(os.path.join(path, "dataframe.pkl"))
        logger.info(f"Saved vector store to {path}")

    def load(self, path: Optional[str] = None) -> bool:
        path = path or settings.vector_store_dir
        index_path = os.path.join(path, "index.faiss")
        if not os.path.exists(index_path):
            logger.warning(f"No saved index found at {path}")
            return False
        self.index = faiss.read_index(index_path)
        with open(os.path.join(path, "id_map.pkl"), "rb") as f:
            self.id_map = pickle.load(f)
        df_path = os.path.join(path, "dataframe.pkl")
        if os.path.exists(df_path):
            self.df = pd.read_pickle(df_path)
        logger.info(f"Loaded vector store with {self.index.ntotal} vectors")
        return True

    def semantic_search(self, query: str, top_k: int = 5,
                        metadata_filters: Optional[Dict] = None) -> List[Tuple[int, float]]:
        query_emb = self.embedder.encode_query(query).astype(np.float32)
        query_emb = np.expand_dims(query_emb, axis=0)
        scores, indices = self.index.search(query_emb, top_k * 3)
        results = []
        df_filtered = self.df.copy()
        if metadata_filters:
            df_filtered = filter_by_metadata(
                df_filtered,
                severity=metadata_filters.get('severity'),
                attack_type=metadata_filters.get('attack_type'),
                asset=metadata_filters.get('asset')
            )
        filtered_ids = set(df_filtered['id'].tolist())
        for idx, score in zip(indices[0], scores[0]):
            if idx < 0 or idx >= len(self.id_map):
                continue
            doc_id = self.id_map[idx]
            if doc_id in filtered_ids:
                results.append((doc_id, float(score)))
                if len(results) >= top_k:
                    break
        if not results:
            for idx, score in zip(indices[0], scores[0]):
                if idx < 0 or idx >= len(self.id_map):
                    continue
                doc_id = self.id_map[idx]
                results.append((doc_id, float(score)))
                if len(results) >= top_k:
                    break
        return results

    def get_document(self, doc_id: int) -> Optional[Dict]:
        if self.df is None:
            return None
        matches = self.df[self.df['id'] == doc_id]
        if len(matches) == 0:
            return None
        return matches.iloc[0].to_dict()
