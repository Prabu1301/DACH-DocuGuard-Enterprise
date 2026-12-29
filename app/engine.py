import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import chromadb
from sentence_transformers import SentenceTransformer

from app.audit import log_audit_event

CONFIDENCE_THRESHOLD = 0.42
MAX_CONTEXT_TOKENS = 450
CHUNK_WORD_SIZE = 65
CHUNK_OVERLAP = 12
EMBEDDING_MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

DEPT_POLICY_FILES = {
    "hr": "data/hr_policies.md",
    "legal": "data/legal_policies.md",
    "it": "data/it_policies.md",
}


def count_tokens(text: str) -> int:
    words = [w for w in text.strip().split() if w]
    return math.ceil(len(words) * 1.3)


def chunk_text(text: str, source_name: str, department: str) -> List[Dict]:
    sections = [sec.strip() for sec in text.split("## ") if sec.strip()]
    chunks: List[Dict] = []
    seen_hashes = set()
    chunk_counter = 1

    for section in sections:
        lines = section.splitlines()
        section_title = lines[0].strip()
        body = " ".join(line.strip() for line in lines[1:] if line.strip())
        words = body.split()
        if not words:
            continue

        step = max(1, CHUNK_WORD_SIZE - CHUNK_OVERLAP)
        for start in range(0, len(words), step):
            chunk_str = f"{section_title}: {' '.join(words[start : start + CHUNK_WORD_SIZE])}"
            key = chunk_str.lower()
            if key in seen_hashes:
                continue
            seen_hashes.add(key)

            chunks.append(
                {
                    "chunk_id": f"{department.upper()}-CHK-{chunk_counter:03d}",
                    "text": chunk_str,
                    "metadata": {
                        "source": source_name,
                        "department": department,
                        "section": section_title,
                        "token_count": count_tokens(chunk_str),
                        "indexed_at": datetime.now(timezone.utc).isoformat(),
                    },
                }
            )
            chunk_counter += 1

    return chunks


class DocuGuardEnterpriseEngine:
    def __init__(self, collection_name: str = "dach_enterprise_policies"):
        self.collection_name = collection_name
        self.model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        self.client = chromadb.Client()
        self.collection = self._reset_collection()
        self.ingest_all()

    def _reset_collection(self):
        try:
            self.client.delete_collection(self.collection_name)
        except Exception:
            pass
        return self.client.create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def ingest_all(self) -> Dict[str, int]:
        """Hot-reload all department markdown files into ChromaDB."""
        self.collection = self._reset_collection()
        counts: Dict[str, int] = {}

        for dept, file_path in DEPT_POLICY_FILES.items():
            path = Path(file_path)
            if not path.exists():
                counts[dept] = 0
                continue
            raw_text = path.read_text(encoding="utf-8").strip()
            chunks = chunk_text(raw_text, path.name, dept)
            if not chunks:
                counts[dept] = 0
                continue

            self.collection.add(
                ids=[c["chunk_id"] for c in chunks],
                documents=[c["text"] for c in chunks],
                metadatas=[c["metadata"] for c in chunks],
                embeddings=self.model.encode(
                    [c["text"] for c in chunks], normalize_embeddings=True
                ).tolist(),
            )
            counts[dept] = len(chunks)

        return counts

    def semantic_search(self, query: str, department: str, top_k: int = 2) -> List[Tuple[str, float, Dict]]:
        """Enforce strict department-level RBAC filter BEFORE retrieval."""
        query_vec = self.model.encode([query], normalize_embeddings=True).tolist()
        results = self.collection.query(
            query_embeddings=query_vec,
            n_results=top_k,
            where={"department": department},
        )

        ranked_hits: List[Tuple[str, float, Dict]] = []
        docs = results.get("documents", [[]])[0]
        distances = results.get("distances", [[]])[0]
        metas = results.get("metadatas", [[]])[0]

        for doc, dist, meta in zip(docs, distances, metas):
            similarity = round(max(0.0, 1.0 - float(dist)), 4)
            ranked_hits.append((doc, similarity, meta))

        return ranked_hits

    def run_query(
        self,
        query: str,
        department: str,
        user_role: str = "employee",
        mode: str = "live",
    ) -> Dict:
        start_time = time.perf_counter()
        hits = self.semantic_search(query, department=department, top_k=2)

        top_score = hits[0][1] if hits else 0.0
        best_text = hits[0][0] if hits else ""

        selected_chunks = []
        used_tokens = count_tokens(query)
        for text, score, meta in hits:
            chunk_tokens = meta.get("token_count", count_tokens(text))
            if used_tokens + chunk_tokens <= MAX_CONTEXT_TOKENS and score >= CONFIDENCE_THRESHOLD:
                selected_chunks.append((text, score, meta))
                used_tokens += chunk_tokens

        if top_score < CONFIDENCE_THRESHOLD or not selected_chunks:
            decision = "ESCALATE_TO_HITL"
            citations: List[str] = []
            internal_answer = (
                f"[ESCALATE_TO_HITL] Top similarity score ({top_score:.2f}) is below "
                f"threshold ({CONFIDENCE_THRESHOLD:.2f}) for department '{department}'."
            )
        else:
            decision = "AUTO_APPROVED_GROUNDED"
            citations = [
                f"{m['source']} :: {m['section']} (score={s:.2f})"
                for _, s, m in selected_chunks
            ]
            internal_answer = f"Grounded Policy Answer ({department.upper()}): {best_text}"

        # Shadow mode logs decisions silently without exposing generated answer to end user
        surfaced_answer = (
            "[SHADOW_MODE] Logged for review only — no auto-answer surfaced to end user."
            if mode == "shadow"
            else internal_answer
        )

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        payload = {
            "department": department,
            "user_role": user_role,
            "mode": mode,
            "query": query,
            "decision": decision,
            "top_similarity_score": top_score,
            "token_budget_used": used_tokens,
            "max_token_budget": MAX_CONTEXT_TOKENS,
            "latency_ms": latency_ms,
            "citations": [] if mode == "shadow" else citations,
            "answer": surfaced_answer,
            "n8n_agent_routing": {
                "target_agent": (
                    "HITL_Reviewer_Queue"
                    if decision == "ESCALATE_TO_HITL"
                    else f"{department.upper()}_Compliance_Agent"
                ),
                "requires_human_signoff": decision == "ESCALATE_TO_HITL" or mode == "shadow",
            },
        }

        log_audit_event(
            {
                "department": department,
                "user_role": user_role,
                "mode": mode,
                "decision": decision,
                "top_similarity_score": top_score,
                "token_budget_used": used_tokens,
                "latency_ms": latency_ms,
            }
        )
        return payload