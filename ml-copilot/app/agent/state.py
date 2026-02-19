from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

    task: str
    dataset_path: str
    rag_context: Optional[str]  # None = ещё не вычислен; "" = вычислен, но результатов нет
    current_code: str
    execution_result: str
    has_error: bool
    iterations: int
