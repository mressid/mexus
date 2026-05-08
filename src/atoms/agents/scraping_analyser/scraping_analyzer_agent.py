from src._config.config import Settings
from src.atoms.rag.providers import get_llm_provider
from langchain.agents import create_agent
from langchain.messages import SystemMessage
from .scraping_analyzer_tools import get_tools

_AGENT_ANALYZER_SYSTEM_PROMPT = """
You are a web page analyzer.

Classify the content and extract schema.

Return JSON only if you find schema contain image {"message": "ELEMENT_FOUND", schema: {}}.

in case of you couln't find any thing return {"message": "ELEMENT_NOT_FOUND"}.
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