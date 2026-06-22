import os
import shutil
from typing import List, Dict, Optional, Tuple
import pandas as pd
import numpy as np
from whoosh.index import create_in, open_dir, exists_in
from whoosh.fields import Schema, TEXT, ID, NUMERIC
from whoosh.qparser import MultifieldParser, OrGroup
from whoosh.scoring import BM25F
from backend.config import settings
from backend.pipeline.preprocessing import filter_by_metadata
import logging

logger = logging.getLogger(__name__)


class WhooshKeywordIndex:
    def __init__(self):
        self.index_dir = settings.whoosh_index_dir
        self.schema = Schema(
            doc_id=ID(stored=True, unique=True),
            attack_type=TEXT(stored=True),
            severity=TEXT(stored=True),
            protocol=TEXT(stored=True),
            asset_affected=TEXT(stored=True),
            description=TEXT(stored=True),
            mitigation_steps=TEXT(stored=True),
            text_for_search=TEXT(stored=True)
        )

    def build_index(self, df: pd.DataFrame) -> None:
        if os.path.exists(self.index_dir):
            shutil.rmtree(self.index_dir)
        os.makedirs(self.index_dir, exist_ok=True)
        ix = create_in(self.index_dir, self.schema)
        writer = ix.writer()
        for _, row in df.iterrows():
            writer.add_document(
                doc_id=str(row['id']),
                attack_type=str(row.get('attack_type', '')),
                severity=str(row.get('severity', '')),
                protocol=str(row.get('protocol', '')),
                asset_affected=str(row.get('asset_affected', '')),
                description=str(row.get('description', '')),
                mitigation_steps=str(row.get('mitigation_steps', '')),
                text_for_search=str(row.get('text_for_search', ''))
            )
        writer.commit()
        logger.info(f"Built Whoosh index with {len(df)} documents")

    def keyword_search(self, query: str, top_k: int = 10,
                       metadata_filters: Optional[Dict] = None,
                       df: Optional[pd.DataFrame] = None) -> List[Tuple[int, float]]:
        if not exists_in(self.index_dir):
            logger.warning("Whoosh index does not exist")
            return []
        ix = open_dir(self.index_dir)
        filtered_ids = None
        if metadata_filters and df is not None:
            filtered_df = filter_by_metadata(
                df,
                severity=metadata_filters.get('severity'),
                attack_type=metadata_filters.get('attack_type'),
                asset=metadata_filters.get('asset')
            )
            filtered_ids = set(filtered_df['id'].astype(str).tolist())
        results = []
        with ix.searcher(weighting=BM25F()) as searcher:
            qp = MultifieldParser(
                ["text_for_search", "description", "attack_type", "mitigation_steps"],
                schema=self.schema,
                group=OrGroup
            )
            q = qp.parse(query)
            hits = searcher.search(q, limit=top_k * 2)
            for hit in hits:
                doc_id = int(hit['doc_id'])
                if filtered_ids is None or str(doc_id) in filtered_ids:
                    score = hit.score
                    results.append((doc_id, float(score)))
                    if len(results) >= top_k:
                        break
        return results


class HybridSearchEngine:
    def __init__(self, vector_store, keyword_index, df: pd.DataFrame):
        self.vector_store = vector_store
        self.keyword_index = keyword_index
        self.df = df
        self.top_k = settings.top_k_hybrid
        self.semantic_weight = settings.hybrid_weight_semantic
        self.keyword_weight = settings.hybrid_weight_keyword

    def search(self, query: str, top_k: int = None,
               metadata_filters: Optional[Dict] = None) -> List[Dict]:
        top_k = top_k or self.top_k
        semantic_results = self.vector_store.semantic_search(
            query, top_k=top_k, metadata_filters=metadata_filters
        )
        keyword_results = self.keyword_index.keyword_search(
            query, top_k=top_k, metadata_filters=metadata_filters, df=self.df
        )
        score_map = {}
        for doc_id, score in semantic_results:
            score_map[doc_id] = score_map.get(doc_id, 0) + score * self.semantic_weight
        for doc_id, score in keyword_results:
            score_map[doc_id] = score_map.get(doc_id, 0) + score * self.keyword_weight
        ranked_ids = sorted(score_map.items(), key=lambda x: x[1], reverse=True)[:top_k]
        results = []
        for doc_id, score in ranked_ids:
            doc = self.vector_store.get_document(doc_id)
            if doc:
                doc['similarity_score'] = round(score, 4)
                results.append(doc)
        return results
