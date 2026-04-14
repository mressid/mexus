from src.config import Settings
from src.rag.providers import get_llm_provider
from langchain.agents import create_agent
from langchain.messages import SystemMessage
from .scraping_analyzer_tools import get_tools

_AGENT_ANALYZER_SYSTEM_PROMPT = """
You are an expert in schema extraction from html documents,
given chunked html document you will find and create a schema for elements like products, jobs, posts... m
keep in mind that documents are chunked so it is ok if you don't find any element just return ELEMENT_NOT_FOUND
"""

def _build_agent(settings: Settings):
    provider = get_llm_provider(settings.llm_provider)
    llm = provider.build(settings)
    return create_agent(
        llm,
        tools=get_tools(),
        system_prompt=SystemMessage(_AGENT_ANALYZER_SYSTEM_PROMPT)
    )

def get_analyzer_agent(settings: Settings):
    return _build_agent(settings)