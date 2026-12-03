"""Role-aware retrieval over the pgvector knowledge base.

Results are gathered in priority order (the startup's own memory, then role
documents, then general knowledge), de-duplicated and trimmed to a token budget.
"""

import asyncio
import hashlib
import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional

from tenacity import retry, retry_if_not_exception_type, stop_after_attempt, wait_exponential

from app.config import GOOGLE_API_KEY
from app.db.supabase_client import get_supabase
from app.errors import ConfigurationError
from app.logger import logger

EMBEDDING_MODEL = "gemini-embedding-2"
EMBEDDING_DIMENSIONS = 768  # must match the VECTOR column in schema.sql

MAX_CONTEXT_TOKENS = 1800
CHUNK_SIZE = 700
CHUNK_OVERLAP = 100
CHARS_PER_TOKEN = 4

TIER_LIMITS = {"startup": 4, "decisions": 2, "report": 2, "timeline": 1, "role": 3, "general": 2}


@dataclass
class RAGResult:
    similarity: float
    content: str
    source: str = ""
    role: str = "all"
    doc_type: str = "general"
    tags: list = field(default_factory=list)
    chunk_id: str = ""

    @property
    def source_label(self) -> str:
        parts = [self.source, ", ".join(self.tags[:2])]
        return " | ".join(p for p in parts if p) or "knowledge base"


class GeminiEmbeddings:
    def __init__(self, api_key: str):
        from google import genai
        from google.genai import types

        self._client = genai.Client(api_key=api_key)
        self._config = types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSIONS)

    def embed_query(self, text: str) -> list[float]:
        response = self._client.models.embed_content(model=EMBEDDING_MODEL, contents=text, config=self._config)
        return list(response.embeddings[0].values)


@lru_cache(maxsize=1)
def get_embeddings() -> GeminiEmbeddings:
    if not GOOGLE_API_KEY:
        raise ConfigurationError("GOOGLE_API_KEY is required to use the knowledge base.")
    return GeminiEmbeddings(GOOGLE_API_KEY)


def chunk_text(text: str, source: str = "") -> list[dict]:
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE * CHARS_PER_TOKEN,
        chunk_overlap=CHUNK_OVERLAP * CHARS_PER_TOKEN,
        separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
    )
    pieces = splitter.split_text(text)
    slug = re.sub(r"[^a-z0-9_]", "_", source.lower())[:40] or "doc"
    base_id = f"{slug}_{hashlib.md5(text.encode()).hexdigest()[:8]}"
    return [
        {"text": piece, "chunk_id": f"{base_id}:{i}", "chunk_index": i, "total_chunks": len(pieces)}
        for i, piece in enumerate(pieces)
    ]


def _deduplicate(results: list[RAGResult]) -> list[RAGResult]:
    best: dict[str, RAGResult] = {}
    for result in results:
        key = result.chunk_id or result.content[:100]
        if key not in best or result.similarity > best[key].similarity:
            best[key] = result
    return list(best.values())


def _fit_budget(results: list[RAGResult], max_tokens: int = MAX_CONTEXT_TOKENS) -> list[RAGResult]:
    kept, used = [], 0
    for result in sorted(results, key=lambda r: r.similarity, reverse=True):
        used += len(result.content) // CHARS_PER_TOKEN
        if used > max_tokens:
            break
        kept.append(result)
    return kept


async def _search(
    query_vector: list[float],
    limit: int,
    role: Optional[str] = None,
    startup_id: Optional[str] = None,
    doc_type: Optional[str] = None,
    tag: Optional[str] = None,
) -> list[RAGResult]:
    params = {"query_embedding": query_vector, "match_count": limit}
    filters = {"p_role": role, "p_startup_id": startup_id, "p_doc_type": doc_type}
    params.update({key: value for key, value in filters.items() if value})

    try:
        response = await asyncio.to_thread(lambda: get_supabase().rpc("match_knowledge_v2", params).execute())
    except Exception as e:
        logger.warning("knowledge_search_failed", error=str(e))
        return []

    return [
        RAGResult(
            similarity=float(row.get("similarity") or 0),
            content=row.get("content") or "",
            source=row.get("source") or "",
            role=row.get("role") or "all",
            doc_type=row.get("doc_type") or "general",
            tags=row.get("tags") or [],
            chunk_id=row.get("chunk_id") or "",
        )
        for row in response.data or []
        if not tag or tag in (row.get("tags") or [])
    ]


async def retrieve_docs(query: str, role: str, startup_id: Optional[str] = None, limit: int = 5) -> list[RAGResult]:
    if not GOOGLE_API_KEY:
        return []
    vector = await asyncio.to_thread(get_embeddings().embed_query, query)

    searches = []
    if startup_id:
        memory = {"startup_id": startup_id, "doc_type": "startup"}
        searches.append(_search(vector, TIER_LIMITS["startup"], **memory))
        searches += [_search(vector, TIER_LIMITS[tag], tag=tag, **memory) for tag in ("decisions", "report", "timeline")]
    searches.append(_search(vector, TIER_LIMITS["role"], role=role, doc_type="general"))
    searches.append(_search(vector, TIER_LIMITS["general"], role="all", doc_type="general"))

    results = [result for batch in await asyncio.gather(*searches) for result in batch]
    if not any(r.doc_type == "general" for r in results):
        results += await _search(vector, limit, doc_type="general")

    return _fit_budget(_deduplicate(results))[:limit]


def format_context(results: list[RAGResult], startup_name: str = "") -> str:
    memory_label = f"[{startup_name} Company Memory]" if startup_name else "[Startup Memory]"
    sections = []
    for doc_type, label in (("startup", memory_label), ("general", "[Role Knowledge & Frameworks]")):
        matching = sorted((r for r in results if r.doc_type == doc_type), key=lambda r: r.similarity, reverse=True)
        if matching:
            lines = [f"• {r.content.strip()[:500]}\n  [Source: {r.source_label}]" for r in matching]
            sections.append(label + "\n" + "\n".join(lines))
    return "\n\n".join(sections)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_not_exception_type(ConfigurationError),
    reraise=True,
)
async def add_documents(
    texts: list[str],
    role: str = "all",
    source: str = "",
    tags: Optional[list[str]] = None,
    doc_type: str = "general",
    startup_id: Optional[str] = None,
    chunk: bool = True,
) -> int:
    """Embed and store documents. Returns the number of chunks inserted."""
    embeddings = get_embeddings()
    rows = []
    for text in texts:
        if chunk:
            pieces = chunk_text(text, source)
        else:
            digest = hashlib.md5(text.encode()).hexdigest()[:8]
            pieces = [{"text": text, "chunk_id": f"{source or 'doc'}:{digest}", "chunk_index": 0, "total_chunks": 1}]
        for piece in pieces:
            rows.append({
                "content": piece["text"],
                "embedding": await asyncio.to_thread(embeddings.embed_query, piece["text"]),
                "metadata": {"chunk_index": piece["chunk_index"], "total_chunks": piece["total_chunks"]},
                "role": role,
                "source": source or None,
                "tags": tags or [],
                "doc_type": doc_type,
                "startup_id": startup_id,
                "chunk_id": piece["chunk_id"],
            })
    if rows:
        await asyncio.to_thread(lambda: get_supabase().table("knowledge_base").insert(rows).execute())
    return len(rows)


async def delete_document(source: str) -> int:
    response = await asyncio.to_thread(
        lambda: get_supabase().table("knowledge_base").delete().eq("source", source).execute()
    )
    return len(response.data or [])


async def reindex_document(source: str, texts: list[str], **options) -> int:
    await delete_document(source)
    return await add_documents(texts=texts, source=source, **options)


async def list_sources() -> list[dict]:
    response = await asyncio.to_thread(
        lambda: get_supabase().table("knowledge_base").select("source, role, doc_type").execute()
    )
    sources: dict[str, dict] = {}
    for row in response.data or []:
        name = row.get("source") or "(unset)"
        entry = sources.setdefault(
            name, {"source": name, "role": row.get("role"), "doc_type": row.get("doc_type"), "chunk_count": 0}
        )
        entry["chunk_count"] += 1
    return sorted(sources.values(), key=lambda s: s["chunk_count"], reverse=True)


async def add_startup_memory(startup_id: str, texts: list[str], metadatas: list[dict], startup_name: str = "") -> int:
    """Store what happened in a meeting as memory scoped to one startup."""
    total = 0
    for text, meta in zip(texts, metadatas):
        category = meta.get("category", "memory")
        executive = meta.get("executive", "")
        tags = [category] + ([executive.lower().replace(" ", "_")] if executive else [])
        source = "/".join(p for p in (startup_name or startup_id, category, executive) if p)
        total += await add_documents(
            [text], role=executive or "all", source=source, tags=tags,
            doc_type="startup", startup_id=startup_id, chunk=False,
        )
    return total
