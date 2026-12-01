from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages

class InvestigationState(TypedDict, total=False):
    query: str
    repository_id: str
    repository_root: str
    mode: str
    messages: Annotated[list, add_messages]
    tool_results: list[dict]
    evidence: list[dict]
    activity: list[dict]
    iteration: int
    final_response: str
    citation_validation: dict
    error: str
