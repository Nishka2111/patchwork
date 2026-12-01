"""Best-effort redaction for obvious secret values in repository excerpts."""
import re

PATTERNS=[
    re.compile(r"(?i)(\b(?:api[_-]?key|secret|password|passwd|token|access[_-]?key|client[_-]?secret)\b\s*[:=]\s*)(['\"]?)[^\s,'\";]{6,}\2"),
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),
    re.compile(r"\b(gh[pousr]_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]

def redact_secrets(text: str) -> str:
    out=text
    out=PATTERNS[0].sub(lambda m:m.group(1)+m.group(2)+"[REDACTED]",out)
    for pattern in PATTERNS[1:]: out=pattern.sub("[REDACTED SECRET]",out)
    return out
