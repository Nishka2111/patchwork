"""Run the static retrieval fixture against an initialized repository index."""
from evaluation.dataset import QUERIES
from retrieval.retriever import search
from evaluation.metrics import precision_at_k, hit_rate

def evaluate(repository_id: str, files: list[dict], k: int=5) -> dict:
    rows=[]
    for case in QUERIES:
        result=search(repository_id,case["query"],files,k)
        expected=set(case["expected_paths"])
        rows.append({"query":case["query"],"precision_at_k":precision_at_k(result,expected,k),"hit_rate":hit_rate(result,expected,k),"retrieved_paths":[x["metadata"].get("file_path") for x in result]})
    return {"cases":rows,"mean_precision_at_k":sum(x["precision_at_k"] for x in rows)/len(rows) if rows else 0,"hit_rate":sum(x["hit_rate"] for x in rows)/len(rows) if rows else 0}
