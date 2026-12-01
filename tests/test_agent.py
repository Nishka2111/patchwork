from types import SimpleNamespace
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool
import agent.graph as graph_module

def test_langgraph_tool_loop_and_stopping(monkeypatch, tmp_path):
    (tmp_path/"src").mkdir()
    (tmp_path/"src/auth.py").write_text("def authorize():\n    return True\n")
    calls=[]

    @tool
    def inspect(value: str) -> str:
        """Inspect one item."""
        calls.append(value)
        return "inspected " + value

    class FakeModel:
        def bind_tools(self, _tools): return self
        def invoke(self, messages):
            count=sum(isinstance(m,ToolMessage) for m in messages)
            if count<2:
                return AIMessage(content="",tool_calls=[{"name":"inspect","args":{"value":str(count)},"id":f"call-{count}","type":"tool_call"}])
            return AIMessage(content="Authorization is checked here [src/auth.py:1-2].")

    monkeypatch.setattr(graph_module,"build_tools",lambda *_args,**_kwargs:[inspect])
    monkeypatch.setattr(graph_module,"get_chat_model",lambda:FakeModel())
    monkeypatch.setattr(graph_module,"settings",SimpleNamespace(max_agent_iterations=3,top_k=2))
    result=graph_module.investigate(str(tmp_path),"repo",[],"Trace authorization")
    assert calls==["0","1"]
    assert result["iteration"]==2
    assert "[src/auth.py:1-2]" in result["final_response"]
    assert result["citation_validation"]["valid_count"]==1

def test_empty_model_response_is_explained(monkeypatch, tmp_path):
    class FakeModel:
        def bind_tools(self, _tools): return self
        def invoke(self, _messages): return AIMessage(content="")

    monkeypatch.setattr(graph_module,"build_tools",lambda *_args,**_kwargs:[])
    monkeypatch.setattr(graph_module,"get_chat_model",lambda:FakeModel())
    monkeypatch.setattr(graph_module,"settings",SimpleNamespace(max_agent_iterations=3,top_k=2))
    result=graph_module.investigate(str(tmp_path),"repo",[],"Which files matter?")
    assert "finished without returning an answer" in result["final_response"]

def test_provider_text_blocks_are_rendered(monkeypatch, tmp_path):
    class FakeModel:
        def bind_tools(self, _tools): return self
        def invoke(self, _messages): return AIMessage(content=[{"type":"text","text":"The entry point is app.py."}])

    monkeypatch.setattr(graph_module,"build_tools",lambda *_args,**_kwargs:[])
    monkeypatch.setattr(graph_module,"get_chat_model",lambda:FakeModel())
    monkeypatch.setattr(graph_module,"settings",SimpleNamespace(max_agent_iterations=3,top_k=2))
    result=graph_module.investigate(str(tmp_path),"repo",[],"Which files matter?")
    assert result["final_response"]=="The entry point is app.py."
