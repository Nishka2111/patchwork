"""Repository file allowlist and exclusions."""
from pathlib import PurePosixPath

SUPPORTED = {".py":"Python", ".js":"JavaScript", ".jsx":"JavaScript", ".ts":"TypeScript", ".tsx":"TypeScript", ".java":"Java", ".c":"C", ".cpp":"C++", ".h":"C/C++", ".hpp":"C++", ".go":"Go", ".rs":"Rust", ".html":"HTML", ".css":"CSS", ".json":"JSON", ".yaml":"YAML", ".yml":"YAML", ".md":"Markdown", ".sql":"SQL", ".sh":"Shell", ".txt":"Text", ".toml":"TOML", ".xml":"XML", ".ini":"Config", ".gradle":"Gradle", ".properties":"Config"}
IMPORTANT_NAMES = {"requirements.txt", "package.json", "pyproject.toml", "pipfile", "pom.xml", "cargo.toml", "go.mod", "gemfile", "composer.json", "makefile", "dockerfile"}
EXCLUDED_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "env", "dist", "build", ".next", "coverage", "vendor", ".idea", ".vscode", "target", "site-packages"}
EXCLUDED_NAMES = {".env", ".env.local", ".env.production", ".ds_store"}
LOCK_NAMES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "pipfile.lock", "cargo.lock", "composer.lock"}

def classify_path(path: str) -> tuple[bool, str, str]:
    p = PurePosixPath(path)
    if any(part.lower() in EXCLUDED_DIRS for part in p.parts) or p.name.lower() in EXCLUDED_NAMES or p.name.lower().startswith(".env"):
        return False, "", "excluded"
    if p.name.lower() in LOCK_NAMES:
        return False, "", "lockfile"
    lang = "Dependency/config" if p.name.lower() in IMPORTANT_NAMES else SUPPORTED.get(p.suffix.lower())
    if not lang:
        return False, "", "unsupported"
    if p.name.lower().endswith(".min.js") or p.name.lower().endswith(".min.css"):
        return False, lang, "generated"
    return True, lang, "supported"
