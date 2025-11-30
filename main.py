import os
import json
from dotenv import load_dotenv

from state import AgentState, Step, WorkingMemory, WorkflowMemory
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI
from langchain_community.tools.tavily_search import TavilySearchResults
from jinja2 import Environment, FileSystemLoader

load_dotenv()


def get_llm():
    xai_key = os.getenv("XAI_API_KEY")
    if xai_key:
        return ChatOpenAI(model="grok-2", temperature=0.2, api_key=xai_key, base_url="https://api.x.ai/v1")
    return ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

llm = get_llm()
env = Environment(loader=FileSystemLoader("templates"))
template = env.get_template("prompt.jinja")

def get_search_tool():
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return None
    try:
        return TavilySearchResults(max_results=6)
    except Exception:
        return None

def render_prompt(state: AgentState) -> str:
    return template.render(state=state)

def agent_node(state: AgentState):
    prompt = render_prompt(state)
    state.working.add("system", prompt)

    try:
        response = llm.invoke(state.working.to_openai_format())
        answer = response.content
    except Exception as e:
        answer = f"LLM error: {str(e)}"
    state.working.add("assistant", answer)

    lower = answer.lower()

    if state.workflow.current_step == Step.PLAN or "przechodzę do research" in lower:
        state.workflow.current_step = Step.RESEARCH
        return state

    if state.workflow.current_step == Step.RESEARCH:
        tool = get_search_tool()
        if tool:
            try:
                result = tool.invoke(state.workflow.task)
                state.workflow.research_notes = json.dumps(result, indent=2, ensure_ascii=False)
            except Exception as e:
                state.workflow.research_notes = json.dumps({
                    "error": f"Tavily invoke failed: {str(e)}"
                }, ensure_ascii=False)
        else:
            state.workflow.research_notes = json.dumps({
                "info": "Brak TAVILY_API_KEY – pomiń lub ustaw w .env"
            }, ensure_ascii=False)
        state.workflow.current_step = Step.WRITE
        return state

    if state.workflow.current_step == Step.WRITE or "wersja robocza gotowa" in lower:
        draft_src = answer if answer else f"Wersja robocza: {state.workflow.task}"
        state.workflow.draft = draft_src
        state.workflow.current_step = Step.FACT_CHECK
        return state

    if state.workflow.current_step == Step.FACT_CHECK or "fact-check zakończony" in lower:
        state.workflow.current_step = Step.FINISH
        return state

    return state

workflow = StateGraph(AgentState)
workflow.add_node("agent", agent_node)
workflow.set_entry_point("agent")
workflow.add_conditional_edges("agent", lambda s: END if s.workflow.current_step == Step.FINISH else "agent")

memory = MemorySaver()
app = workflow.compile(checkpointer=memory)


if __name__ == "__main__":
    print("HyperAgent-1 GOTOWY\n")
    task = input("Twoje zadanie: ") or "Pełny raport: Przyszłość LangGraph i agentów AI w Polsce 2025–2027"
    
    initial_state = AgentState(
        workflow=WorkflowMemory(task=task)
    )
    
    config = {"configurable": {"thread_id": "main"}}
    
    print("\n" + "="*60)
    for s in app.stream(initial_state, config, stream_mode="values"):
        pass
    
    print("\nZADANIE ZAKOŃCZONE – sprawdź Streamlit!")
