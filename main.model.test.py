#!/usr/bin/env python3
"""Standalone CLI to test LLM providers without retrieval."""

from __future__ import annotations

import argparse
import sys

from langchain_core.messages import HumanMessage, SystemMessage

from src._config.config import Settings, get_settings
from src.atoms.rag.providers import get_llm_provider, list_llm_providers


def _build_settings_with_overrides(
    settings: Settings,
    provider: str | None,
    model: str | None,
) -> Settings:
    updates: dict[str, str] = {}
    if provider:
        updates["llm_provider"] = provider
    if model:
        updates["llm_model"] = model
    return settings.model_copy(update=updates) if updates else settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Test LLMs independently from retrieval/vector search.",
    )
    parser.add_argument(
        "question",
        help="Prompt to send directly to the configured LLM.",
    )
    parser.add_argument(
        "--provider",
        help="Override LLM provider for this run.",
    )
    parser.add_argument(
        "--model",
        help="Override LLM model for this run.",
    )
    parser.add_argument(
        "--system",
        default="You are a concise assistant.",
        help="System prompt to prepend.",
    )
    parser.add_argument(
        "--list-providers",
        action="store_true",
        help="List available LLM providers and exit.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.list_providers:
        print("Available LLM providers:")
        for name in list_llm_providers():
            print(f"- {name}")
        return 0

    settings = _build_settings_with_overrides(get_settings(), args.provider, args.model)

    try:
        provider = get_llm_provider(settings.llm_provider)
        print("Selected provider is ", provider)
        llm = provider.build(settings)
        response = llm.invoke(
            [
                SystemMessage(content=args.system),
                HumanMessage(content=args.question),
            ]
        )
    except Exception as exc:
        print(f"LLM test failed: {exc}", file=sys.stderr)
        return 1

    content = response.content if isinstance(response.content, str) else str(response.content)
    print(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
