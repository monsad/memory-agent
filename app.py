import streamlit as st
from main import app, AgentState, WorkflowMemory
import time

st.set_page_config(page_title="HyperAgent-1", layout="wide")
st.title("HyperAgent-1")
st.markdown("**Jeden agent. Zero chaosu. Pełna kontrola.**")

col1, col2 = st.columns([1, 2])

with col1:
    st.header("Nowe zadanie")
    task = st.text_area("Co mam zrobić?", height=150, value="Pełny raport: Przyszłość LangGraph i agentów AI w Polsce 2025–2027")
    
    if st.button("START", type="primary"):
        st.session_state.history = []  # czyścimy poprzednią sesję
        
        with st.spinner("HyperAgent-1 pracuje..."):
            initial_state = AgentState(workflow=WorkflowMemory(task=task))
            config = {"configurable": {"thread_id": f"st_{int(time.time())}"}}
            
            for raw_state in app.stream(initial, config, stream_mode="values"):
                if isinstance(raw_state, AgentState):
                    proper_state = raw_state
                elif isinstance(raw_state, dict):
                    proper_state = AgentState(**raw_state)
                else:
                    try:
                        proper_state = AgentState.model_validate(raw_state)
                    except Exception:
                        proper_state = AgentState()
                st.session_state.history.append(proper_state)
        
        st.success("Zadanie zakończone!")

with col2:
    st.header("Live przebieg")
    
    if "history" in st.session_state and st.session_state.history:
        for i, state in enumerate(st.session_state.history):
            # Teraz state to prawdziwy AgentState – działa!
            with st.expander(f"Krok {i+1} → {state.workflow.current_step.value}", expanded=True):
                if state.working.messages:
                    last_msg = state.working.messages[-1]
                    role = last_msg["role"].upper()
                    content = last_msg["content"]
                    st.markdown(f"**{role}**: {content}")
                
                if state.workflow.research_notes:
                    with st.expander("Wyniki researchu (Tavily)", expanded=False):
                        st.json(state.workflow.research_notes)
    else:
        st.info("Wpisz zadanie i kliknij START")

st.divider()

