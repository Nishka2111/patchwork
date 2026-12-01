"""Small deterministic retrieval fixture; expected paths are not performance claims."""
SAMPLE_FILES=[
    {"path":"src/auth.py","content":"def create_token(user):\n    return sign(user)\n", "metadata":{"file_path":"src/auth.py","language":"Python","start_line":1,"end_line":2,"content_hash":"auth"}},
    {"path":"src/db.py","content":"def connect():\n    return psycopg.connect(DATABASE_URL)\n", "metadata":{"file_path":"src/db.py","language":"Python","start_line":1,"end_line":2,"content_hash":"db"}},
]
QUERIES=[{"query":"create authentication token", "expected_paths":["src/auth.py"]},{"query":"connect postgres database", "expected_paths":["src/db.py"]}]
