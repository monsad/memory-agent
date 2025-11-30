import time
import uuid
from typing import List, Dict, Any, Optional
from enum import Enum

from pydantic import BaseModel, Field
try:
    from loguru import logger
except Exception:
    import logging
    class _LoggerShim:
        def __init__(self):
            self._logger = logging.getLogger("hyperagent")
            handler = logging.StreamHandler()
            formatter = logging.Formatter("%(message)s")
            handler.setFormatter(formatter)
            if not self._logger.handlers:
                self._logger.addHandler(handler)
            self._logger.setLevel(logging.INFO)
        def opt(self, **kwargs):
            return self
        def info(self, msg):
            self._logger.info(msg)
    logger = _LoggerShim()


# ===================== KROKI PROCESU =====================
class Step(str, Enum):
    PLAN = "PLAN"
    RESEARCH = "RESEARCH"
    WRITE = "WRITE"
    FACT_CHECK = "FACT_CHECK"
    FINISH = "FINISH"


# ===================== CORE =====================
class CoreMemory(BaseModel):
    identity: str = "Jesteś HyperAgent-1"
    rules: List[str] = Field(
        default_factory=list
    )

    def model_post_init(self, __context) -> None:
        if not self.rules:
            self.rules = [
                "Zawsze używaj narzędzi gdy potrzebujesz aktualnych faktów",
                "Nigdy nie halucynuj dat, liczb, nazw firm",
                "Bądź konkretny, profesjonalny i zwięzły",
                "Zawsze kończ zadanie"
            ]

class UserProfile(BaseModel):
    name: str = "User"
    user_id: str = Field(default="user_default")

    preferences: List[str] = Field(default_factory=list)
    language: str = "pl"


# ===================== WORKFLOW  =====================
class WorkflowMemory(BaseModel):
    current_step: Step = Step.PLAN
    task: str = ""
    research_notes: Optional[str] = None
    draft: Optional[str] = None
    feedback: Optional[str] = None
    attempts: int = 0


# ===================== WORKING  =====================
class WorkingMemory(BaseModel):
    messages: List[Dict[str, Any]] = Field(default_factory=list)

    def add(
        self,
        role: str,
        content: str,
        name: Optional[str] = None,
        tool_call_id: Optional[str] = None,
        **extra_metadata
    ) -> None:
        """Dodaje wiadomość z timestampem i ładnym logiem"""
        entry = {
            "role": role,
            "content": content,
            "timestamp": time.time(),
            "name": name,
            "tool_call_id": tool_call_id,
            **extra_metadata
        }
        self.messages.append(entry)

        # Kolorowe logi w konsoli
        color_map = {
            "system": "cyan",
            "user": "green",
            "assistant": "blue",
            "tool": "yellow"
        }
        color = color_map.get(role, "white")
        short_content = content[:120] + "..." if len(content) > 120 else content
        logger.opt(colors=True).info(f"<{color}><bold>[{role.upper()}]</bold></{color}> {short_content}")

    def last(self, n: int = 1) -> List[Dict[str, Any]]:
        return self.messages[-n:]

    def clear(self) -> None:
        self.messages.clear()

    def to_openai_format(self) -> List[Dict[str, str]]:
        """Czysty format dla llm.invoke()"""
        result = []
        for msg in self.messages:
            base = {"role": msg["role"], "content": msg["content"]}
            if msg.get("name"):
                base["name"] = msg["name"]
            if msg.get("tool_call_id"):
                base["tool_call_id"] = msg["tool_call_id"]
            result.append(base)
        return result


# ===================== GŁÓWNY STAN =====================
class AgentState(BaseModel):
    core: CoreMemory = Field(default_factory=CoreMemory)
    user: UserProfile = Field(default_factory=UserProfile)
    workflow: WorkflowMemory = Field(default_factory=WorkflowMemory)
    working: WorkingMemory = Field(default_factory=WorkingMemory)
