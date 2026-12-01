"""Safe ZIP extraction, filtering ignored paths before the processing cap."""
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import zipfile
from ingestion.file_filter import classify_path

class UnsafeArchiveError(ValueError):
    pass

@dataclass
class ExtractionResult:
    paths: list[Path]
    archive_files: int
    excluded_files: int

def safe_extract_zip(
    archive: str | Path,
    destination: str | Path,
    max_size_bytes: int,
    max_files: int,
    max_file_size_bytes: int | None = None,
) -> ExtractionResult:
    root = Path(destination).resolve()
    root.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    total = 0
    excluded = 0
    processed_candidates = 0
    seen_paths: set[str] = set()
    try:
        with zipfile.ZipFile(archive) as zf:
            members = [m for m in zf.infolist() if not m.is_dir()]
            for info in members:
                raw = info.filename.replace("\\", "/")
                rel = PurePosixPath(raw)
                if rel.is_absolute() or ".." in rel.parts or not rel.parts:
                    raise UnsafeArchiveError(f"Unsafe archive path: {info.filename}")
                normalized = PurePosixPath(*rel.parts).as_posix()
                target = (root / Path(*rel.parts)).resolve()
                if target != root and root not in target.parents:
                    raise UnsafeArchiveError(f"Unsafe archive path: {info.filename}")
                supported, _, _ = classify_path(normalized)
                too_large = max_file_size_bytes is not None and info.file_size > max_file_size_bytes
                if not supported or too_large:
                    excluded += 1
                    continue
                total += info.file_size
                if total > max_size_bytes:
                    raise UnsafeArchiveError("Indexed files exceed the configured uncompressed size limit.")
                normalized_key = normalized.casefold()
                if normalized_key in seen_paths:
                    raise UnsafeArchiveError(f"Duplicate indexed archive path: {info.filename}")
                seen_paths.add(normalized_key)
                # Only reject symlinks that would otherwise be extracted. Excluded
                # trees such as venvs are never written, so their links are harmless.
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise UnsafeArchiveError(f"Symbolic links are not allowed in indexed files: {info.filename}")
                processed_candidates += 1
                if processed_candidates > max_files:
                    raise UnsafeArchiveError(
                        f"Archive contains more than {max_files:,} supported files after exclusions. "
                        "Exclude additional source trees or increase MAX_FILES."
                    )
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as source, target.open("wb") as output:
                    while block := source.read(1024 * 1024):
                        output.write(block)
                extracted.append(target)
    except zipfile.BadZipFile as exc:
        raise UnsafeArchiveError("The uploaded file is not a valid ZIP archive.") from exc
    return ExtractionResult(paths=extracted, archive_files=len(members), excluded_files=excluded)
