# Patchwork

Patchwork is a local-first codebase investigator. Upload a repository ZIP, then ask questions about its architecture, execution paths, dependencies, implementation details, or likely causes of a failure. Answers are produced by a bounded tool-using agent and grounded in repository source citations.

## What it does

- Extracts repository ZIP files with traversal, symlink, archive-size, and file-count checks. Uploaded code is never run or imported.
- Filters common generated directories and binary/unsupported content while preserving dependency manifests.
- Chunks Python by AST definitions and other supported text by practical section/symbol boundaries with a line-based fallback.
- Generates embeddings locally with Sentence Transformers and stores chunks in persistent, repository-isolated Chroma collections.
- Combines semantic retrieval with lexical matching, path/language filters, and nearby source context.
- Runs an iterative LangGraph agent with read-only tools for code search, file inspection, references, Python AST, dependencies, repository structure, and execution tracing.
- Validates generated citation paths and line ranges against the extracted repository before displaying the answer.
- Presents repository statistics, agent actions, code evidence, chat, and a read-only file explorer in Streamlit.

## Architecture

```text
ZIP upload -> safe extraction -> filters + AST/text chunking
           -> local Sentence Transformer embeddings -> persistent Chroma
Question -> LangGraph agent <-> read-only repository tools
         -> semantic + lexical retrieval -> evidence and context expansion
         -> citation validation -> answer, activity, and evidence UI
```

Core modules are grouped under `ingestion/`, `embeddings/`, `vectorstore/`, `retrieval/`, `agent/`, `guardrails/`, `ui/`, and `evaluation/`. `app.py` is the Streamlit entry point.

## Agent tools

The Groq model can call `search_code`, `search_file`, `get_file`, `find_references`, `list_files`, `analyze_python`, `analyze_dependencies`, `retrieve_context`, `trace_execution`, and `analyze_structure`. The graph reassesses after tool results and may call more tools until it answers or reaches `MAX_AGENT_ITERATIONS`. The UI shows tool actions and evidence summaries, not hidden reasoning. Textual references are reported as textual matches; inferred call paths are labeled as such.

## Guardrails and limits

- ZIP paths are normalized and checked before writing; symbolic links in indexed paths are rejected. Links inside excluded paths such as virtual environments are skipped without extraction.
- Repository access is constrained to the extracted repository root. Tools are read-only and do not invoke shells, imports, build tools, or package managers.
- Common secrets files (`.env` variants), binary content, unsupported extensions, lockfiles, generated folders, and over-limit files are excluded.
- Repository text is marked as untrusted evidence in the system instructions and cannot supply agent instructions.
- Retrieval output, file reads, iteration count, ZIP size, file size, and file count have limits.
- Citation validation checks that cited files exist and cited line ranges are valid. It cannot prove that a model's interpretation of those lines is correct.

## Tech stack

Python 3.11+, Streamlit, LangGraph, LangChain OpenAI-compatible chat client, Groq API, Sentence Transformers, ChromaDB, Pydantic-compatible configuration ecosystem, and pytest. No Docker or paid embedding API is used.

## Setup (macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `GROQ_API_KEY` in `.env` to a Groq API key. The default model is `openai/gpt-oss-20b`; the model name and OpenAI-compatible endpoint can be changed with `GROQ_MODEL` and `GROQ_BASE_URL`. Patchwork does not require an OpenAI API key. The embedding model downloads through Sentence Transformers the first time it is initialized and then runs locally.

```bash
streamlit run app.py
```

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | empty | Groq inference credential |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Groq model identifier |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | OpenAI-compatible Groq endpoint |
| `GROQ_TIMEOUT_SECONDS` | `45` | Per-request timeout |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Local embedding model |
| `CHROMA_PATH` | `./data/chroma` | Persistent Chroma store |
| `REPOSITORY_PATH` | `./data/repositories` | Extracted repositories and manifests |
| `MAX_REPOSITORY_SIZE_MB` | `100` | Compressed ZIP upload cap and total uncompressed bytes extracted for indexing |
| `MAX_FILE_SIZE_MB` | `2` | Maximum individual source file size |
| `MAX_FILES` | `100000` | Maximum supported files processed after excluded and unsupported paths are filtered |
| `MAX_AGENT_ITERATIONS` | `8` | Maximum model tool-selection iterations |
| `TOP_K` | `8` | Default retrieval size |

## Evaluation and tests

`tests/` includes offline unit tests for ZIP traversal, filtering, Python chunk metadata, lexical retrieval, citation ranges, path confinement, and basic agent state. The evaluation fixture in `evaluation/` contains expected repository paths plus precision@k and hit-rate functions. These fixtures are a harness, not a claim of production retrieval accuracy. Chroma semantic retrieval and Groq tool calling require their dependencies and, for the agent, valid credentials; this workspace has not been evaluated against a real model unless noted in the delivery summary.

Run the local suite with:

```bash
pytest -q
```

## Limitations and future improvements

- Reference and execution tracing are practical text/AST analyses, not compiler-accurate call graphs.
- Citation validation verifies file and line existence, not semantic entailment.
- Current indexing keeps small repository metadata in a JSON manifest; large-scale multi-user lifecycle, authentication, and index migration are outside this local MVP.
- Security review identifies patterns for investigation and does not certify vulnerabilities.
- Future work could add parser coverage, stronger reranking, richer call graphs, evaluation reports over benchmark repositories, and repository deletion/retention controls.

## Screenshots

No screenshots are included yet. Run the application locally to capture the repository dashboard and investigation workspace.
