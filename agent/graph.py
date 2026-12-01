"""Bounded LangGraph investigate/tool/reassess loop."""
import json, re
from typing import Any
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from agent.state import InvestigationState
from agent.prompts import SYSTEM_PROMPT
from agent.tools import build_tools
from config.llm import get_chat_model
from config.settings import settings
from guardrails.citation_validator import validate_citations

def _evidence_from(messages: list[Any]) -> list[dict]:
    evidence=[]
    for msg in messages:
        if not isinstance(msg,ToolMessage): continue
        raw=msg.content if isinstance(msg.content,str) else str(msg.content)
        try: data=json.loads(raw)
        except Exception: continue
        rows=data if isinstance(data,list) else [data]
        for row in rows:
            if not isinstance(row,dict): continue
            meta=row.get("metadata",row)
            path=meta.get("file_path"); start=meta.get("start_line",row.get("line")); end=meta.get("end_line",start)
            if path and start:
                item={"file_path":path,"start_line":int(start),"end_line":int(end or start),"source_content":row.get("text",row.get("context",{}).get("text","")),"retrieval_method":row.get("method","tool"),"tool":msg.name or "tool","relevance":row.get("score")}
                if item not in evidence: evidence.append(item)
    return evidence

def _message_text(content: Any) -> str:
    """Normalize both plain-text and provider-block message content."""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts=[]
        for block in content:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(part for part in parts if part).strip()
    return ""

def build_investigation_graph(root: str, repository_id: str, files: list[dict]):
    tools=build_tools(root,repository_id,files,settings.top_k)
    model=get_chat_model(); bound=model.bind_tools(tools)
    tool_node=ToolNode(tools,handle_tool_errors=True)
    def agent_node(state: InvestigationState):
        messages=state.get("messages",[])
        if not messages: messages=[SystemMessage(content=SYSTEM_PROMPT),HumanMessage(content=f"Mode: {state.get('mode','General Investigation')}\nQuestion: {state.get('query','')}\nUse tools to ground findings in this repository.")]
        elif not isinstance(messages[0],SystemMessage): messages=[SystemMessage(content=SYSTEM_PROMPT),*messages]
        current=int(state.get("iteration",0))
        response=(bound if current < settings.max_agent_iterations else model).invoke(messages)
        new_iter=current+1 if getattr(response,"tool_calls",[]) else current
        activity=list(state.get("activity",[]))
        activity.append({"action":"Analyzing query" if current==0 else "Reassessing evidence","summary":"Selecting the next investigation step from the available repository evidence."})
        return {"messages":[response],"iteration":new_iter,"activity":activity}
    def tools_node(state: InvestigationState):
        last=state["messages"][-1]
        calls=getattr(last,"tool_calls",[]) or []
        activity=list(state.get("activity",[]))
        for call in calls:
            args=call.get("args",{})
            detail=args.get("query") or args.get("symbol") or args.get("path") or args.get("pattern") or "repository"
            activity.append({"action":call.get("name","Tool execution").replace("_"," ").title(),"summary":str(detail)[:180]})
        result=tool_node.invoke(state)
        merged=[*state.get("messages",[]),*result.get("messages",[])]
        return {"messages":result.get("messages",[]),"activity":activity,"evidence":_evidence_from(merged)}
    def route(state: InvestigationState):
        last=state["messages"][-1]
        return "tools" if getattr(last,"tool_calls",[]) and state.get("iteration",0)<=settings.max_agent_iterations else "finish"
    def finish(state: InvestigationState):
        last=state["messages"][-1]
        answer=_message_text(getattr(last,"content",""))
        if not answer:
            answer=("The agent finished without returning an answer. Try asking a more specific question, "
                    "such as which entry point, dependency manifest, or configuration files are relevant "
                    "to a particular task.")
        validation=validate_citations(answer,root)
        invalid={c["citation"] for c in validation["citations"] if not c["valid"]}
        for citation in invalid: answer=answer.replace(citation,"[unverified citation removed]")
        activity=list(state.get("activity",[])); activity.append({"action":"Validating citations","summary":f"Checked {len(validation['citations'])} source citation(s); {validation['valid_count']} verified."})
        if validation["invalid_count"]: answer += "\n\nSome citations could not be verified and were removed."
        return {"final_response":answer,"citation_validation":validation,"activity":activity}
    builder=StateGraph(InvestigationState)
    builder.add_node("agent",agent_node); builder.add_node("tools",tools_node); builder.add_node("finish",finish)
    builder.add_edge(START,"agent"); builder.add_conditional_edges("agent",route,{"tools":"tools","finish":"finish"}); builder.add_edge("tools","agent"); builder.add_edge("finish",END)
    return builder.compile()

def investigate(root: str, repository_id: str, files: list[dict], query: str, mode: str="General Investigation", history: list|None=None) -> dict:
    graph=build_investigation_graph(root,repository_id,files)
    messages=list(history or [])
    if not messages: messages=[SystemMessage(content=SYSTEM_PROMPT)]
    messages.append(HumanMessage(content=f"Mode: {mode}\nQuestion: {query}\nUse tools to ground findings in this repository."))
    result=graph.invoke({"query":query,"repository_id":repository_id,"repository_root":root,"mode":mode,"messages":messages,"tool_results":[],"evidence":[],"activity":[],"iteration":0})
    return result
