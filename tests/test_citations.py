from guardrails.citation_validator import validate_citations

def test_citation_ranges(tmp_path):
    (tmp_path/"src").mkdir(); (tmp_path/"src/a.py").write_text("one\ntwo\nthree\n")
    result=validate_citations("Works [src/a.py:1-2], bad [src/no.py:1] and [src/a.py:2-9].",tmp_path)
    assert result["valid_count"]==1 and result["invalid_count"]==2
