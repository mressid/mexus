#!/usr/bin/env python3
"""Standalone CLI to test vector database search without LLM generation."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from langchain_core.documents import Document

from src._config.config import Settings, get_settings
from src.atoms.rag.embeddings import get_embeddings
from src.atoms.rag.vector_store import (
    get_vector_store,
    list_vector_db_providers,
    upsert_documents,
)


def _build_settings_with_overrides(
    settings: Settings,
    embedding_provider: str | None,
    model: str | None,
    vector_db_provider: str | None,
) -> Settings:
    updates: dict[str, str] = {}
    if embedding_provider:
        updates["embedding_provider"] = embedding_provider
    if model:
        updates["embedding_model"] = model
    if vector_db_provider:
        updates["vector_db_provider"] = vector_db_provider
    return settings.model_copy(update=updates) if updates else settings


def _preview(text: str, limit: int = 260) -> str:
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3] + "..."


def _chunk_id_for(text: str, index: int) -> str:
    payload = f"manual::{index}::{text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _create_collection(
    settings: Settings,
    collection_name: str,
    embeddings,
    force_recreate: bool,
) -> None:
    provider_name = settings.vector_db_provider.lower().strip()

    if provider_name == "qdrant":
        from qdrant_client import QdrantClient
        from qdrant_client.http.models import Distance, VectorParams

        client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
            prefer_grpc=settings.qdrant_prefer_grpc,
        )
        vector_size = len(embeddings.embed_query("dimension_probe"))

        if force_recreate:
            client.recreate_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )
            print(
                f"Collection '{collection_name}' recreated with vector size {vector_size}."
            )
            return

        try:
            client.get_collection(collection_name)
            print(f"Collection '{collection_name}' already exists.")
        except Exception:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )
            print(
                f"Collection '{collection_name}' created with vector size {vector_size}."
            )
        return

    # For non-Qdrant providers, creating/opening the vector store is the closest equivalent.
    get_vector_store(
        settings=settings,
        embeddings=embeddings,
        collection_name=collection_name,
    )
    print(
        f"Collection '{collection_name}' is ready for provider '{settings.vector_db_provider}'."
    )


def _insert_documents(
    settings: Settings,
    collection_name: str,
    embeddings,
    inline_texts: list[str],
    file_paths: list[str],
    title: str,
    url: str,
) -> int:
    texts: list[str] = [text for text in inline_texts if text.strip()]
    for file_path in file_paths:
        content = Path(file_path).read_text(encoding="utf-8").strip()
        if content:
            texts.append(content)

    if not texts:
        raise ValueError("No insertable text provided. Use --insert-text or --insert-file.")

    docs: list[Document] = []
    for idx, text in enumerate(texts):
        docs.append(
            Document(
                page_content=text,
                metadata={
                    "chunk_id": _chunk_id_for(text, idx),
                    "title": title,
                    "url": url,
                    "source": "main.db.test.py",
                    "chunk_index": idx,
                    "embedding_model": settings.embedding_model,
                    "embedding_model_provider": settings.embedding_provider
                },
            )
        )

    vector_store = get_vector_store(
        settings=settings,
        embeddings=embeddings,
        collection_name=collection_name,
    )
    return upsert_documents(vector_store, docs)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Test vector DB retrieval independently from LLM generation.",
    )
    parser.add_argument("query", nargs="?", help="Search query to run against the configured vector DB.")
    parser.add_argument(
        "--collection",
        help="Collection name to query. Defaults to DEFAULT_COLLECTION.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        help="Number of results. Defaults to DEFAULT_TOP_K.",
    )
    parser.add_argument(
        "--provider",
        help="Override embedding provider for this run.",
    )
    parser.add_argument(
        "--db-provider",
        help="Override vector DB provider for this run.",
    )
    parser.add_argument(
        "--model",
        help="Override embedding model for this run.",
    )
    parser.add_argument(
        "--list-db-providers",
        action="store_true",
        help="List available vector DB providers and exit.",
    )
    parser.add_argument(
        "--create-collection",
        action="store_true",
        help="Create (or validate) the target collection before other operations.",
    )
    parser.add_argument(
        "--force-recreate",
        action="store_true",
        help="Recreate the collection (Qdrant only). This deletes existing data.",
    )
    parser.add_argument(
        "--insert-text",
        action="append",
        default=[],
        help="Insert raw text into the collection. Can be used multiple times.",
    )
    parser.add_argument(
        "--insert-file",
        action="append",
        default=[],
        help="Insert file content into the collection. Can be used multiple times.",
    )
    parser.add_argument(
        "--insert-title",
        default="Manual insert",
        help="Metadata title to attach to inserted documents.",
    )
    parser.add_argument(
        "--insert-url",
        default="manual://main.db.test",
        help="Metadata URL to attach to inserted documents.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.list_db_providers:
        print("Available vector DB providers:")
        for name in list_vector_db_providers():
            print(f"- {name}")
        return 0

    settings = _build_settings_with_overrides(
        get_settings(),
        args.provider,
        args.model,
        args.db_provider,
    )
    collection = args.collection or settings.default_collection
    top_k = args.top_k or settings.default_top_k
    should_insert = bool(args.insert_text or args.insert_file)
    did_work = False

    try:
        embeddings = get_embeddings(settings)

        if args.create_collection:
            _create_collection(
                settings=settings,
                collection_name=collection,
                embeddings=embeddings,
                force_recreate=args.force_recreate,
            )
            did_work = True

        if should_insert:
            inserted = _insert_documents(
                settings=settings,
                collection_name=collection,
                embeddings=embeddings,
                inline_texts=args.insert_text,
                file_paths=args.insert_file,
                title=args.insert_title,
                url=args.insert_url,
            )
            print(f"Inserted {inserted} document(s) into '{collection}'.")
            did_work = True

        if args.query:
            vector_store = get_vector_store(
                settings=settings,
                embeddings=embeddings,
                collection_name=collection,
            )
            results = vector_store.similarity_search_with_score(args.query, k=top_k)
        elif did_work:
            return 0
        else:
            parser.error(
                "No operation requested. Provide query text, --create-collection, or --insert-text/--insert-file."
            )
    except Exception as exc:
        print(f"DB test failed: {exc}", file=sys.stderr)
        return 1

    if not results:
        print("No results found.")
        return 0

    for rank, (doc, score) in enumerate(results, start=1):
        title = doc.metadata.get("title", "untitled")
        url = doc.metadata.get("url", "unknown")
        chunk_id = doc.metadata.get("chunk_id", "")
        print(f"[{rank}] score={score:.6f}")
        print(f"title: {title}")
        print(f"url: {url}")
        if chunk_id:
            print(f"chunk_id: {chunk_id}")
        print(f"preview: {_preview(doc.page_content)}")
        print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
