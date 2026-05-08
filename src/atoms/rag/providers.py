from abc import ABC, abstractmethod
from typing import TypeVar
from src.atoms.alogging import logger
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_openrouter import ChatOpenRouter
from langchain_google_genai import ChatGoogleGenerativeAI


from src._config.config import Settings

_EMBEDDING_PROVIDER_REGISTRY: dict[str, type["EmbeddingProvider"]] = {}
_LLM_PROVIDER_REGISTRY: dict[str, type["LLMProvider"]] = {}

TEmbeddingProvider = TypeVar("TEmbeddingProvider", bound="EmbeddingProvider")
TLLMProvider = TypeVar("TLLMProvider", bound="LLMProvider")


def embedding_provider(*names: str):
    """Class decorator used to register embedding providers by name aliases."""

    def decorator(cls: type[TEmbeddingProvider]) -> type[TEmbeddingProvider]:
        for name in names:
            normalized = name.lower().strip()
            if not normalized:
                continue
            logger.info("EMBEDDING PROVIDER %s REGISTRED" % name)
            _EMBEDDING_PROVIDER_REGISTRY[normalized] = cls
        return cls

    return decorator


def llm_provider(*names: str):
    """Class decorator used to register LLM providers by name aliases."""
    
    def decorator(cls: type[TLLMProvider]) -> type[TLLMProvider]:
        for name in names:
            normalized = name.lower().strip()
            if not normalized:
                continue
            logger.info("LLM PROVIDER %s REGISTRED" % name)
            _LLM_PROVIDER_REGISTRY[normalized] = cls
        return cls

    return decorator


class EmbeddingProvider(ABC):
    @abstractmethod
    def build(self, settings: Settings) -> Embeddings:
        raise NotImplementedError


class LLMProvider(ABC):
    @abstractmethod
    def build(self, settings: Settings) -> BaseChatModel:
        raise NotImplementedError


@embedding_provider("openai", "openai_compatible")
class OpenAIEmbeddingProvider(EmbeddingProvider):
    def build(self, settings: Settings) -> Embeddings:
        if not settings.embedding_api_key:
            raise ValueError("EMBEDDING_API_KEY is not configured")

        kwargs: dict[str, str] = {}
        if settings.embedding_base_url:
            kwargs["base_url"] = settings.embedding_base_url

        logger.info("OpenAI embedding model %s invoked" % settings.embedding_model)
        return OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.embedding_api_key,
            **kwargs,
        )


@embedding_provider("ollama")
class OllamaEmbeddingProvider(EmbeddingProvider):
    def build(self, settings: Settings) -> Embeddings:
        from langchain_ollama import OllamaEmbeddings

        kwargs: dict[str, str] = {}
        if settings.embedding_base_url:
            kwargs["base_url"] = settings.embedding_base_url

        logger.info("Ollama embedding model %s invoked" % settings.embedding_model)
        return OllamaEmbeddings(model=settings.embedding_model, **kwargs)


@embedding_provider("openrouter")
class OpenRouterEmbeddingProvider(EmbeddingProvider):
    def build(self, settings: Settings) -> Embeddings:
        api_key = settings.openrouter_api_key or settings.embedding_api_key
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY or EMBEDDING_API_KEY is not configured")

        base_url = settings.openrouter_base_url or "https://openrouter.ai/api/v1"
        
        logger.info("OpenRouter embedding model %s invoked" % settings.embedding_model)
        return OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=api_key,
            base_url=base_url,
        )


@llm_provider("openai", "openai_compatible")
class OpenAILLMProvider(LLMProvider):
    def build(self, settings: Settings) -> BaseChatModel:
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY is not configured")

        kwargs: dict[str, str] = {}
        if settings.llm_base_url:
            kwargs["base_url"] = settings.llm_base_url
        logger.info("OpenAI llm model %s invoked" % settings.embedding_model)
        return ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            temperature=0,
            **kwargs,
        )
    

@llm_provider("google")
class GoogleLLMProvider(LLMProvider):
    def build(self, settings: Settings) -> BaseChatModel:
        if not settings.google_gemini_api_key:
            raise ValueError("Gemini API key is not configured")

        logger.info("Google llm model %s invoked" % settings.google_gemini_model_name)
        return  ChatGoogleGenerativeAI(
            model=settings.google_gemini_model_name,
            api_key=settings.google_gemini_api_key,
        )


@llm_provider("openrouter")
class OpenRouterLLMProvider(LLMProvider):
    def build(self, settings: Settings) -> BaseChatModel:
        api_key = settings.openrouter_api_key or settings.llm_api_key
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY or LLM_API_KEY is not configured")
        
        logger.info("OpenRouter llm model %s invoked" % settings.llm_model)
        return ChatOpenRouter(
            model=settings.llm_model,
            api_key=api_key,
            temperature=0,
        )


@llm_provider("ollama")
class OllamaLLMProvider(LLMProvider):
    def build(self, settings: Settings) -> BaseChatModel:
        from langchain_ollama import ChatOllama

        kwargs: dict[str, str] = {}
        if settings.llm_base_url:
            kwargs["base_url"] = settings.llm_base_url

        logger.info("Ollama llm model %s invoked" % settings.llm_model)
        return ChatOllama(model=settings.llm_model, temperature=0, **kwargs)


def get_embedding_provider(name: str) -> EmbeddingProvider:
    normalized = name.lower().strip()
    provider_cls = _EMBEDDING_PROVIDER_REGISTRY.get(normalized)
    if provider_cls:
        logger.info("EMBEDDING PROVIDER IS :", name)
        return provider_cls()
    raise ValueError(f"Unsupported embedding provider: {name}")


def get_llm_provider(name: str) -> LLMProvider:
    normalized = name.lower().strip()
    provider_cls = _LLM_PROVIDER_REGISTRY.get(normalized)
    if provider_cls:
        logger.info("LLM PROVIDER IS :", name)
        return provider_cls()
    raise ValueError(f"Unsupported llm provider: {name}")


def list_embedding_providers() -> list[str]:
    return sorted(_EMBEDDING_PROVIDER_REGISTRY.keys())


def list_llm_providers() -> list[str]:
    return sorted(_LLM_PROVIDER_REGISTRY.keys())
