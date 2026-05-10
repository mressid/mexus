from src._config.config import Settings
from src.core.rag.providers import get_llm_provider
from langchain.agents import create_agent
from langchain.messages import SystemMessage, HumanMessage, AIMessage
from .scraping_analyzer_tools import get_tools
from src.core.logging import logger
from langchain_text_splitters import RecursiveCharacterTextSplitter
import time
import json

_AGENT_ANALYZER_SYSTEM_PROMPT = """
You are a web page structural analyzer. Your goal is to identify repeating items (like products, job postings, or blog posts) and provide their technical schema.

For a given HTML snippet, you must:
1. Identify the 'item_type' (e.g., "job", "product", "post").
2. Define a hierarchical 'schema' for this item.
3. Each node in the schema must have:
   - 'name': The field name (e.g., "title", "price", "company").
   - 'unique_class': The specific CSS class or ID used for this element.
   - 'selector': The type of selector ("id", "tag", "class", or a full CSS path).
   - 'children': An optional list of nested elements following the same pattern.

Return ONLY a valid JSON object in this format:
{
  "message": "ELEMENT_FOUND",
  "item_type": "string",
  "schema": {
    "name": "root_container",
    "unique_class": "string",
    "selector": "string",
    "children": [
       { "name": "field", "unique_class": "string", "selector": "string", "children": [] }
    ]
  }
}

If no repeating elements or clear item structures are found in this specific snippet, return: {"message": "ELEMENT_NOT_FOUND"}
"""

def _build_agent(settings: Settings):
    provider = get_llm_provider(settings.llm_provider)
    llm = provider.build(settings)
    return llm

def extract_schema_from_context(html_content: str, body_text: str, settings: Settings) -> dict:
    llm = _build_agent(settings)
    
    # Use recursive splitter to handle large HTML content
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=32432,
        chunk_overlap=500,
        separators=["</div>", "</li>", "</tr>", "\n"]
    )
    
    chunks = splitter.split_text(html_content)
    logger.info(f"Analysis: Processing {len(chunks)} HTML chunks for schema extraction")
    
    for i, chunk in enumerate(chunks):
        time.sleep(10) # Rate limiting to avoid hitting provider limits
        prompt = f"""
        ANALYSIS CONTEXT (Chunk {i+1}/{len(chunks)}):
        HTML Snippet: 
        {chunk}
        
        Task: Extract the structured item schema (job, product, etc.) if present in this snippet.
        """
        
        try:
            response = llm.invoke([
                SystemMessage(content=_AGENT_ANALYZER_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ])
            
            # Extract JSON block
            content_list = _extract_ai_response(response)
            print(f"Analysis: Received response for chunk {i+1}, attempting to parse schema ", content_list)
            for result in content_list:
                if result.get("message") == "ELEMENT_FOUND":
                    logger.info(f"Analysis: Found {result.get('item_type')} schema in chunk {i+1}")
                    return result
            
        except Exception as e:
            logger.warning(f"Analyzer failed for chunk {i+1}: {e}")
            continue
            
    return {"message": "ELEMENT_NOT_FOUND"}

def extract_schema_from_text(snippet: str, settings: Settings) -> list[dict]:
    # Legacy wrapper
    res = extract_schema_from_context("", snippet, settings)
    if res.get("message") == "ELEMENT_FOUND":
        return [res]
    return []


def _extract_ai_response(response) -> list[dict]:
    """ Extracts and parses JSON content from an LLM response, handling various formats and potential parsing issues."""
    content = []
    if isinstance(response, list):
        for mesg in response:
            if isinstance(mesg, AIMessage):
                content.append(mesg.content)
            elif isinstance(mesg, str):
                content.append(mesg)
            elif isinstance(mesg, dict) and "content" in mesg:
                content.append(mesg["content"])
            elif isinstance(mesg, dict) and "text" in mesg:
                content.append(mesg["text"])

    elif isinstance(response, AIMessage):
        content.append(response.content)
    elif isinstance(response, str):
        content.append(response)
    elif isinstance(response, dict) and "content" in response:
        content.append(response["content"])
    elif isinstance(response, dict) and "text" in response:
        content.append(response["text"])
    
    def _parse_item_content(item_content):

        if isinstance(item_content, dict):
            if "text" in item_content:
                return json.loads(item_content["text"])
            return item_content
        
        if isinstance(item_content, str):
            start = item_content.find('{')
            end = item_content.rfind('}') + 1
            if start != -1 and end > start:
                try:
                    return json.loads(item_content[start:end])
                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse JSON content: {e}")
                    return None
                
        elif isinstance(item_content, list) and len(item_content) >= 1:         
            return _parse_item_content(item_content[-1])
        
        
        return None
    
    content_parsed = [_parse_item_content(c) for c in content]
    filtered_content = [c for c in content_parsed if c is not None]
    return filtered_content