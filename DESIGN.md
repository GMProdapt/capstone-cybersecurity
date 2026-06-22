# AI-Powered Cybersecurity Incident Response Assistant - Design Document

## Design Decisions

### 1. Architecture: Microservice-style Monolith
**Decision**: Single FastAPI application with modular separation of concerns.
**Rationale**: For a project of this scope, a full microservice architecture adds deployment complexity without proportional benefit. Modular separation within a single process allows clean interfaces while keeping deployment simple. Each module (RAG, agents, pipeline) is independently testable and swappable.

### 2. Vector Database: FAISS
**Decision**: FAISS IndexFlatIP (inner product) for semantic search.
**Rationale**: FAISS is free, runs locally, and is significantly faster than cloud alternatives for datasets under 100K documents. IndexFlatIP provides exact search (no recall loss) with normalized embeddings. For production scale, this could be swapped for Qdrant/Pinecone without architectural changes.

### 3. Keyword Search: Whoosh
**Decision**: Pure-Python BM25F search engine.
**Rationale**: Elasticsearch is overkill for this dataset size. Whoosh provides BM25F ranking, field-weighted search, and requires zero infrastructure. It integrates directly with the Python process.

### 4. Hybrid Search Fusion Strategy
**Decision**: Weighted score fusion (0.7 semantic + 0.3 keyword).
**Rationale**: Semantic search captures intent and paraphrasing, while keyword search ensures exact matches aren't missed. The 70/30 split was chosen empirically to favor semantic understanding while preserving keyword precision.

### 5. LLM Backend: Dual-mode (Local + Groq API)
**Decision**: Support both local transformers (phi-2) and Groq API (llama3-70b).
**Rationale**: Local models work offline with zero API costs but are less capable. Groq provides free-tier access to state-of-the-art models. The config-driven switch allows users to choose based on their needs.

### 6. Threat Prediction: Random Forest
**Decision**: Scikit-learn RandomForestClassifier for attack/severity prediction.
**Rationale**: Random Forest provides built-in feature importance (SHAP-style), handles mixed data types well, requires no GPU, and is interpretable by nature. Deep learning would require more data than our sample provides.

### 7. Input Validation: Pydantic
**Decision**: Strict Pydantic v2 validation on all API inputs.
**Rationale**: Security tools must be robust against malformed input. Pydantic provides IP validation, string length checks, character whitelisting, and type coercion at the API boundary.

### 8. Feedback Loop: SQLite
**Decision**: Local SQLite database for feedback storage.
**Rationale**: Zero infrastructure, atomic writes, and sufficient for single-instance deployments. The schema is designed to track both explicit feedback and implicit query patterns.

## Technology Choices

| Component | Technology | Why |
|-----------|-----------|-----|
| API Framework | FastAPI | Async, auto-docs, Pydantic integration |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | 384-dim, fast, good semantic quality |
| Vector Store | FAISS | Free, local, exact search |
| Keyword Search | Whoosh | Pure Python, BM25F, no infra |
| ML Model | Random Forest | Interpretable, no GPU needed |
| LLM | phi-2 / Groq llama3 | Free tiers, configurable |
| Frontend | Streamlit | Fast prototyping, Python-native |
| Validation | Pydantic v2 | Type-safe, async-ready |
| Feedback Store | SQLite | Atomic, zero-config |

## Scalability Considerations

### Horizontal Scaling
- **Stateless API**: FastAPI is stateless; scale behind a load balancer
- **Vector Store**: FAISS can be sharded across machines or replaced with distributed vector DBs (Weaviate, Qdrant)
- **Keyword Search**: Whoosh is single-node; replace with Elasticsearch for >100K docs

### Performance Bottlenecks
1. **Embedding Generation**: Sentence transformers use CPU/GPU; batch processing helps. For real-time, pre-compute all embeddings.
2. **Hybrid Search**: Currently sequential; parallel execution of semantic + keyword searches would improve latency.
3. **Local LLM**: phi-2 runs on CPU but is slow; Groq API is 10-50x faster. Recommendation: use Groq for production.

### Data Volume
- **<10K incidents**: Current architecture works perfectly
- **10K-100K**: Batch embedding, FAISS IVF indexes, Whoosh still works
- **>100K**: Move to Elasticsearch + distributed vector DB

### Security Considerations
- Input validation prevents injection attacks
- CORS middleware configured for frontend access
- API key authentication can be added for production
- No sensitive data logged by default

## Trade-offs

1. **Local LLM Quality vs Cost**: phi-2 provides basic responses but lacks nuance; Groq provides high-quality analysis but requires internet and an API key
2. **FAISS Exact vs Approximate**: IndexFlatIP is exact but O(n) vs IndexIVFFlat which is approximate but O(log n). We chose exact for correctness given small dataset size.
3. **Synthetic Data vs Real Data**: Sample data is synthetically generated to resemble real incidents. For production use, replace with actual incident data.
4. **Agent Autonomy vs Control**: Individual agents can be called independently or orchestrated. Orchestration provides complete analysis but takes longer.
