from langchain.agents import create_agent
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_openrouter import ChatOpenRouter
from langchain_ollama import ChatOllama
from langchain_google_genai import ChatGoogleGenerativeAI
import chainlit as cl
from chainlit.types import ThreadDict



from dotenv import load_dotenv
import os
load_dotenv()

api_key = os.environ.get("OPENROUTER_API_KEY")
google_api_key = os.environ.get("GOOGLE_API_KEY")

if not api_key:
    raise RuntimeError("No Open Router API Key Were Found!")

open_router_model = ChatOpenRouter(
    model="openai/gpt-oss-120b:free",
    api_key=api_key
)

ollama_model = ChatOllama(
    model="gemma4:e2b",
    temperature=0.4
)

google_model = ChatGoogleGenerativeAI(
    model="gemma-4-31b-it",
    api_key=google_api_key

)

global_tools = [DuckDuckGoSearchRun()]

agent = create_agent(model=google_model, tools=global_tools)


@cl.on_chat_start
def on_chat_start():
    cl.user_session.set("counter", 0)
    cl.user_session.set("history", [])
    cl.user_session.set("session_ready", True)
    print("A new chat session has started!")


@cl.on_chat_resume
async def on_chat_resume(thread: ThreadDict):
    cl.user_session.set("session_ready", True)
    cl.user_session.set("resumed_thread_id", thread.get("id"))
    print("The user resumed a previous chat session!")


def _extract_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return ""

@cl.on_message
async def on_message(message: cl.Message):

    history = cl.user_session.get("history") or []
    history.append({"role": "user", "content": message.content})
    cl.user_session.set("history", history)

    thinking_step = cl.Message(content="Thinking\n")
    answer_msg = cl.Message(content="")
    await thinking_step.send()
    await answer_msg.send()

    async for event in agent.astream_events(
        {
            "messages": [
                *history,
                {"role": "user", "content": message.content},
            ]
        },
        version="v2",
    ):
        event_type = event.get("event")

        if event_type == "on_tool_start":
            continue

        if event_type == "on_tool_end":
            continue

        if event_type == "on_chat_model_stream":
            chunk = event.get("data", {}).get("chunk")
            content = getattr(chunk, "content", None)
            if isinstance(content, list):
                for content_dict in content:
                    if content_dict.get("type") == "thinking":
                        await thinking_step.stream_token(content_dict.get('thinking'))
                    elif content_dict.get("content"):
                        await answer_msg.stream_token(content_dict.get("content"))
            else:
                if content:
                    await answer_msg.stream_token(str(content))

    assistant_text = answer_msg.content or ""
    history.append({"role": "assistant", "content": assistant_text})
    cl.user_session.set("history", history)
     
    await thinking_step.update()
    await answer_msg.update()


    import chainlit as cl


@cl.on_chat_start
async def start():
    # Define the elements you want to display
    elements = [
        cl.Text(content="Here is a side text document", name="text1"),
        cl.Text(content="Here is a page text document", name="text2"),
    ]

    # Setting elements will open the sidebar
    await cl.ElementSidebar.set_elements(elements)
    await cl.ElementSidebar.set_title("Test title")