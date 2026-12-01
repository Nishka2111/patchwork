from __future__ import annotations

import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import streamlit as st

from config.llm import model_status
from config.settings import settings
from guardrails.secrets import redact_secrets
from ingestion.pipeline import index_repository
from ingestion.repository_store import list_repositories, load_manifest, repository_root, save_manifest
from ingestion.zip_handler import UnsafeArchiveError, safe_extract_zip
from ui.styles import CSS
from vectorstore.chroma_manager import delete_repository, replace_repository

st.set_page_config(page_title="Patchwork | Codebase Intelligence", page_icon="P", layout="wide", initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

for key, default in (("repo_id", ""), ("chat", []), ("activity", []), ("evidence", []), ("investigation_error", "")):
    st.session_state.setdefault(key, default)


def brand() -> None:
    st.markdown(
        '<div class="pw-brand"><span class="pw-mark">PW</span><span class="pw-brand-name">PATCHWORK</span></div>'
        '<div class="pw-brand-sub">CODEBASE INTELLIGENCE</div>',
        unsafe_allow_html=True,
    )


def load_files(manifest: dict) -> list[dict]:
    root = repository_root(manifest["repository_id"])
    output = []
    for item in manifest.get("files", []):
        row = dict(item)
        row["metadata"] = {
            "repository_id": manifest["repository_id"], "file_path": item["path"],
            "file_name": item["name"], "language": item["language"],
            "file_size": item["size"], "content_hash": item["hash"],
            "line_count": item["lines"], "file_type": item["file_type"],
        }
        try:
            row["content"] = redact_secrets((root / item["path"]).read_text(encoding="utf-8"))[:150000]
        except Exception:
            row["content"] = ""
        output.append(row)
    return output


def ingest(upload) -> None:
    repository_id = uuid.uuid4().hex
    root = repository_root(repository_id)
    root.mkdir(parents=True, exist_ok=True)
    archive = Path(tempfile.gettempdir()) / f"patchwork-{repository_id}.zip"
    try:
        raw = upload.getvalue()
        if len(raw) > settings.max_repository_size_mb * 1024 * 1024:
            raise UnsafeArchiveError(f"ZIP exceeds the {settings.max_repository_size_mb} MB upload limit.")
        archive.write_bytes(raw)
        extraction = safe_extract_zip(
            archive,
            root,
            settings.max_repository_size_mb * 1024 * 1024,
            settings.max_files,
            settings.max_file_size_mb * 1024 * 1024,
        )
        indexed = index_repository(root, repository_id, settings.max_file_size_mb * 1024 * 1024)
        indexed["stats"]["files_discovered"] = extraction.archive_files
        indexed["stats"]["files_excluded"] += extraction.excluded_files
        if not indexed["files"]:
            raise ValueError("No supported text files were found in the archive.")
        replace_repository(repository_id, indexed["chunks"])
        manifest = {
            "repository_id": repository_id, "name": Path(upload.name).stem,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "stats": indexed["stats"], "files": indexed["files"],
        }
        save_manifest(repository_id, manifest)
        st.session_state.repo_id = repository_id
        st.session_state.chat = []
        st.session_state.activity = []
        st.session_state.evidence = []
        st.session_state.investigation_error = ""
    except Exception:
        shutil.rmtree(root, ignore_errors=True)
        delete_repository(repository_id)
        raise
    finally:
        archive.unlink(missing_ok=True)


def show_upload(upload) -> None:
    if not upload:
        return
    if st.button("Index repository", type="primary", key="index_repository", use_container_width=True):
        with st.spinner("Extracting files, parsing code, and building the local index…"):
            try:
                ingest(upload)
                st.rerun()
            except Exception as exc:
                st.error(str(exc))


def show_landing() -> None:
    left, right = st.columns([1.5, 0.85], gap="large")
    with left:
        st.markdown('<div class="pw-hero">', unsafe_allow_html=True)
        st.markdown('<div class="pw-eyebrow">Repository intelligence</div>', unsafe_allow_html=True)
        st.markdown("# Investigate your code.\n# Follow the evidence.")
        st.markdown(
            '<div class="pw-hero-copy">Explore unfamiliar systems, trace execution paths, and investigate failures with an agent that searches the repository and cites the source behind its findings.</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="pw-hero-rule"></div>', unsafe_allow_html=True)
        st.markdown('<div class="pw-section-label">Start with a repository</div>', unsafe_allow_html=True)
        upload = st.file_uploader("Choose a repository ZIP", type=["zip"], key="landing_upload", label_visibility="collapsed")
        st.caption(f"ZIP files up to {settings.max_repository_size_mb} MB · source stays in local storage · uploaded code is never executed")
        show_upload(upload)
    with right:
        st.markdown('<div style="height:70px"></div><div class="pw-section-label">From question to evidence</div>', unsafe_allow_html=True)
        for number, title, copy in [
            ("01", "Ask in plain language", "Describe a flow, a bug, or a design question."),
            ("02", "The agent investigates", "Search code, inspect files, and follow references across modules."),
            ("03", "Review the sources", "Read a concise explanation with citations checked against the indexed files."),
        ]:
            st.markdown(
                f'<div class="pw-step"><div class="pw-step-no">{number}</div><div><div class="pw-step-title">{title}</div><div class="pw-step-copy">{copy}</div></div></div>',
                unsafe_allow_html=True,
            )
        st.markdown('<div class="pw-section-label" style="margin-top:28px">Questions to try</div>', unsafe_allow_html=True)
        st.markdown(
            '<span class="pw-lang">Trace authentication</span><span class="pw-lang">Find the API entry point</span><span class="pw-lang">Investigate a 500 error</span>',
            unsafe_allow_html=True,
        )


def show_repository(manifest: dict, mode: str) -> None:
    stats = manifest["stats"]
    files = load_files(manifest)
    root = str(repository_root(manifest["repository_id"]))

    st.markdown('<div class="pw-overview">', unsafe_allow_html=True)
    header_left, header_right = st.columns([1, 0.3], vertical_alignment="center")
    with header_left:
        st.markdown(f'<div class="pw-overview-title">{escape(manifest["name"])}</div>', unsafe_allow_html=True)
        st.markdown('<div class="pw-overview-sub">Repository overview</div>', unsafe_allow_html=True)
    with header_right:
        st.markdown('<div class="pw-inline-status"><span class="pw-status"><span class="pw-status-dot"></span>INDEXED</span></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    stat_items = [
        ("FILES INDEXED", stats["files_indexed"]), ("LANGUAGES", len(stats["languages"])),
        ("PYTHON FUNCTIONS", stats["python_functions"]), ("CLASSES", stats["python_classes"]),
        ("CODE CHUNKS", stats["chunks"]),
    ]
    stats_html = ''.join(
        f'<div class="pw-stat-item"><div class="pw-stat-value">{value:,}</div><div class="pw-stat-label">{label}</div></div>'
        for label, value in stat_items
    )
    st.markdown(f'<div class="pw-stats">{stats_html}</div>', unsafe_allow_html=True)
    languages = ''.join(f'<span class="pw-lang">{escape(language)}</span>' for language in stats["languages"])
    st.markdown(languages, unsafe_allow_html=True)
    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    main_col, side_col = st.columns([1.7, 0.78], gap="large")
    with main_col:
        st.markdown('<div class="pw-panel-title">Investigation</div>', unsafe_allow_html=True)
        st.markdown('<div class="pw-panel-sub">Ask about behavior, structure, dependencies, or a failure.</div>', unsafe_allow_html=True)
        if st.session_state.investigation_error:
            st.error(st.session_state.investigation_error)
        if not st.session_state.chat:
            st.markdown(
                '<div class="pw-empty">Your investigation starts with a question. Patchwork will search the repository, inspect relevant source, and show the evidence alongside its answer.</div>',
                unsafe_allow_html=True,
            )
        for message in st.session_state.chat:
            avatar = ":material/person:" if message["role"] == "user" else ":material/terminal:"
            with st.chat_message(message["role"], avatar=avatar):
                st.markdown(message["content"])
        prompt = st.chat_input("Ask a question about this repository")
        if prompt:
            st.session_state.investigation_error = ""
            st.session_state.chat.append({"role": "user", "content": prompt})
            from langchain_core.messages import AIMessage, HumanMessage

            history = [
                HumanMessage(content=message["content"]) if message["role"] == "user" else AIMessage(content=message["content"])
                for message in st.session_state.chat[:-1]
            ]
            with st.spinner("Investigating repository evidence…"):
                try:
                    from agent.graph import investigate
                    result = investigate(root, manifest["repository_id"], files, prompt, mode, history)
                    answer = result.get("final_response", "") or "I could not produce a grounded answer from the available evidence."
                    st.session_state.chat.append({"role": "assistant", "content": answer})
                    st.session_state.activity = result.get("activity", [])
                    st.session_state.evidence = result.get("evidence", [])
                except Exception as exc:
                    st.session_state.investigation_error = (
                        f"Investigation failed ({type(exc).__name__}). Your question is still in the conversation; "
                        "check the model connection and try again."
                    )
            st.rerun()

    with side_col:
        st.markdown('<div class="pw-panel-title">Agent activity</div>', unsafe_allow_html=True)
        if not st.session_state.activity:
            st.markdown('<div class="pw-empty">Investigation steps will appear here after you ask a question.</div>', unsafe_allow_html=True)
        for event in st.session_state.activity:
            st.markdown(
                f'<div class="pw-activity"><b>{escape(str(event["action"]))}</b><div>{escape(str(event["summary"]))}</div></div>',
                unsafe_allow_html=True,
            )
        st.markdown('<div style="height:22px"></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="pw-panel-title">Evidence <span style="color:#77818d;font-weight:400">{len(st.session_state.evidence)}</span></div>', unsafe_allow_html=True)
        if not st.session_state.evidence:
            st.markdown('<div class="pw-panel-sub">Source excerpts will be collected during investigation.</div>', unsafe_allow_html=True)
        for index, evidence in enumerate(st.session_state.evidence):
            title = f'{evidence["file_path"]}:{evidence["start_line"]}-{evidence["end_line"]}'
            with st.expander(title, expanded=index < 2):
                st.markdown(
                    f'<div class="pw-evidence-meta"><span>{escape(str(evidence["tool"]))}</span><span>{escape(str(evidence.get("retrieval_method", "source")))}</span></div>',
                    unsafe_allow_html=True,
                )
                excerpt = evidence.get("source_content", "")
                st.code(excerpt[:7000] if excerpt else "Source lines verified; excerpt unavailable.", language=None)

    with st.expander("Browse repository files"):
        paths = [item["path"] for item in files]
        selected_file = st.selectbox("File", paths, key=f'explorer_{manifest["repository_id"]}', label_visibility="collapsed")
        if selected_file:
            try:
                source = redact_secrets((repository_root(manifest["repository_id"]) / selected_file).read_text(encoding="utf-8"))
            except Exception:
                source = "This file could not be read as UTF-8 text."
            st.code("\n".join(f"{line_number:>4}  {line}" for line_number, line in enumerate(source.splitlines(), 1))[:50000], language=None)
    st.markdown(
        f'<div class="pw-footer-note">{stats["files_excluded"]:,} files excluded · indexed in {stats["duration_seconds"]:.2f}s · {stats["size_bytes"] / 1024:.1f} KB processed · mode: {escape(mode)}</div>',
        unsafe_allow_html=True,
    )


st.sidebar.markdown(
    '<div class="pw-brand"><span class="pw-mark">PW</span><span class="pw-brand-name">PATCHWORK</span></div>'
    '<div class="pw-brand-sub">CODEBASE INTELLIGENCE</div>',
    unsafe_allow_html=True,
)
st.sidebar.markdown('<div class="pw-section-label">Workspace</div>', unsafe_allow_html=True)
repositories = list_repositories()
repository_ids = [item["repository_id"] for item in repositories]
if st.session_state.repo_id not in repository_ids:
    st.session_state.repo_id = repository_ids[0] if repository_ids else ""

active = None
mode = "General Investigation"
if repository_ids:
    labels = {item["repository_id"]: item["name"] for item in repositories}
    chosen = st.sidebar.selectbox(
        "Active repository", repository_ids,
        index=repository_ids.index(st.session_state.repo_id),
        format_func=lambda identifier: labels[identifier],
        label_visibility="collapsed",
    )
    if chosen != st.session_state.repo_id:
        st.session_state.repo_id = chosen
        st.session_state.chat = []
        st.session_state.activity = []
        st.session_state.evidence = []
        st.session_state.investigation_error = ""
    active = load_manifest(st.session_state.repo_id)
    st.sidebar.markdown(
        f'<div class="pw-repo-card"><div class="pw-repo-kicker">Current repository</div>'
        f'<div class="pw-repo-name">{escape(active["name"])}</div>'
        f'<div class="pw-repo-meta">{active["stats"]["files_indexed"]:,} files · {active["stats"]["chunks"]:,} chunks</div></div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown('<div class="pw-section-label">Investigation mode</div>', unsafe_allow_html=True)
    mode = st.sidebar.selectbox(
        "Mode", ["General Investigation", "Debug", "Architecture", "Code Explanation", "Security Review"],
        label_visibility="collapsed",
    )
    ready, model_label = model_status()
    st.sidebar.markdown(
        f'<div class="pw-status"><span class="pw-status-dot" style="background:{"#a8e45c" if ready else "#d6a957"}"></span>{escape(model_label)}</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown('<div style="height:13px"></div>', unsafe_allow_html=True)
    additional_upload = st.sidebar.file_uploader("Add another repository", type=["zip"], key="sidebar_upload")
    show_upload(additional_upload)
    st.sidebar.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
    if st.sidebar.button("Clear conversation", use_container_width=True):
        st.session_state.chat = []
        st.session_state.activity = []
        st.session_state.evidence = []
        st.session_state.investigation_error = ""
        st.rerun()
    if st.sidebar.button("Remove repository", use_container_width=True):
        delete_repository(st.session_state.repo_id)
        shutil.rmtree(repository_root(st.session_state.repo_id), ignore_errors=True)
        st.session_state.repo_id = ""
        st.session_state.chat = []
        st.session_state.activity = []
        st.session_state.evidence = []
        st.session_state.investigation_error = ""
        st.rerun()
else:
    st.sidebar.markdown('<div class="pw-empty">No repository indexed yet. Upload a ZIP to begin.</div>', unsafe_allow_html=True)

if active is None:
    show_landing()
else:
    show_repository(active, mode)
