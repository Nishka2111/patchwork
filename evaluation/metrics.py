def precision_at_k(results: list[dict], expected_paths: set[str], k: int) -> float:
    if k<=0: return 0.0
    found={x.get("metadata",{}).get("file_path",x.get("file_path")) for x in results[:k]}
    return sum(1 for x in results[:k] if x.get("metadata",{}).get("file_path",x.get("file_path")) in expected_paths)/k

def hit_rate(results: list[dict], expected_paths: set[str], k: int) -> float:
    found={x.get("metadata",{}).get("file_path",x.get("file_path")) for x in results[:k]}
    return float(bool(found & expected_paths))
