#!/usr/bin/env python3
"""Create and manage a temporary page-selection PDF cache for pdf-concept-coach."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

try:
    from pypdf import PdfReader, PdfWriter
except ImportError as exc:  # pragma: no cover - depends on local environment
    raise SystemExit(
        "pypdf is required for extract_page_pdf.py. Install it with: pip install pypdf"
    ) from exc


APP_NAME = "pdf-concept-coach"
DEFAULT_SESSION = "default"


def parse_page_spec(page_spec: str) -> list[int]:
    pages: list[int] = []
    for chunk in page_spec.split(","):
        part = chunk.strip()
        if not part:
            continue
        if "-" in part:
            start_text, end_text = part.split("-", 1)
            try:
                start = int(start_text)
                end = int(end_text)
            except ValueError as exc:
                raise SystemExit(f"Invalid page range: {part}") from exc
            if start < 1 or end < 1 or end < start:
                raise SystemExit(f"Invalid page range: {part}")
            pages.extend(range(start, end + 1))
        else:
            try:
                page = int(part)
            except ValueError as exc:
                raise SystemExit(f"Invalid page number: {part}") from exc
            if page < 1:
                raise SystemExit(f"Invalid page number: {part}")
            pages.append(page)
    if not pages:
        raise SystemExit("At least one page number is required.")
    return sorted(dict.fromkeys(pages))


def default_cache_root() -> Path:
    return Path(tempfile.gettempdir()) / APP_NAME


def slugify(value: str) -> str:
    safe = []
    for char in value:
        if char.isalnum() or char in {"-", "_"}:
            safe.append(char.lower())
        else:
            safe.append("-")
    slug = "".join(safe).strip("-")
    return slug or DEFAULT_SESSION


def session_dir(cache_root: Path, session: str) -> Path:
    return cache_root / slugify(session)


def state_file(cache_root: Path, session: str) -> Path:
    return session_dir(cache_root, session) / "state.json"


def load_state(cache_root: Path, session: str) -> dict | None:
    path = state_file(cache_root, session)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def save_state(cache_root: Path, session: str, state: dict) -> None:
    directory = session_dir(cache_root, session)
    directory.mkdir(parents=True, exist_ok=True)
    state_file(cache_root, session).write_text(
        json.dumps(state, indent=2), encoding="utf-8"
    )


def source_fingerprint(pdf_path: Path) -> str:
    stat = pdf_path.stat()
    payload = f"{pdf_path.resolve()}|{stat.st_size}|{stat.st_mtime_ns}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def cleanup_session(cache_root: Path, session: str) -> dict:
    existing = load_state(cache_root, session)
    directory = session_dir(cache_root, session)
    removed = False

    if existing and existing.get("cache_path"):
        cache_path = Path(existing["cache_path"])
        if cache_path.exists():
            cache_path.unlink()
            removed = True

    if directory.exists():
        shutil.rmtree(directory, ignore_errors=True)

    return {
        "session": session,
        "removed": removed or bool(existing),
        "cache_root": str(cache_root),
    }


def format_page_spec(pages: list[int]) -> str:
    if len(pages) == 1:
        return str(pages[0])
    contiguous = pages == list(range(pages[0], pages[-1] + 1))
    if contiguous:
        return f"{pages[0]}-{pages[-1]}"
    return ",".join(str(page) for page in pages)


def extract_pages(cache_root: Path, session: str, pdf_path: Path, page_spec: str) -> dict:
    if not pdf_path.exists():
        raise SystemExit(f"PDF not found: {pdf_path}")

    pdf_path = pdf_path.resolve()
    fingerprint = source_fingerprint(pdf_path)
    pages = parse_page_spec(page_spec)
    normalized_spec = format_page_spec(pages)
    previous = load_state(cache_root, session)

    reader = PdfReader(str(pdf_path))
    total_pages = len(reader.pages)
    if pages[-1] > total_pages:
        raise SystemExit(
            f"Requested pages {normalized_spec} are out of range. PDF has {total_pages} pages."
        )

    if (
        previous
        and previous.get("source_fingerprint") == fingerprint
        and previous.get("page_spec") == normalized_spec
        and previous.get("cache_path")
        and Path(previous["cache_path"]).exists()
    ):
        return {
            "action": "extract",
            "session": session,
            "reused": True,
            "pdf_path": str(pdf_path),
            "page_spec": normalized_spec,
            "pages": pages,
            "total_pages": total_pages,
            "cache_path": previous["cache_path"],
        }

    if previous:
        cleanup_session(cache_root, session)

    directory = session_dir(cache_root, session)
    directory.mkdir(parents=True, exist_ok=True)

    short_hash = fingerprint[:12]
    output_path = directory / f"{short_hash}-pages-{normalized_spec.replace(',', '_')}.pdf"

    writer = PdfWriter()
    for page_number in pages:
        writer.add_page(reader.pages[page_number - 1])
    with output_path.open("wb") as handle:
        writer.write(handle)

    state = {
        "source_path": str(pdf_path),
        "source_fingerprint": fingerprint,
        "page_spec": normalized_spec,
        "pages": pages,
        "total_pages": total_pages,
        "cache_path": str(output_path),
    }
    save_state(cache_root, session, state)

    return {
        "action": "extract",
        "session": session,
        "reused": False,
        "pdf_path": str(pdf_path),
        "page_spec": normalized_spec,
        "pages": pages,
        "total_pages": total_pages,
        "cache_path": str(output_path),
    }


def status_session(cache_root: Path, session: str) -> dict:
    state = load_state(cache_root, session)
    if not state:
        return {
            "action": "status",
            "session": session,
            "has_cache": False,
            "cache_root": str(cache_root),
        }

    cache_path = Path(state.get("cache_path", ""))
    return {
        "action": "status",
        "session": session,
        "has_cache": cache_path.exists(),
        "source_path": state.get("source_path"),
        "page_spec": state.get("page_spec"),
        "pages": state.get("pages"),
        "total_pages": state.get("total_pages"),
        "cache_path": state.get("cache_path"),
        "cache_root": str(cache_root),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract and manage a temporary PDF page-selection cache."
    )
    parser.add_argument(
        "--cache-root",
        default=str(default_cache_root()),
        help="Directory used for temporary cached pages.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    extract_parser = subparsers.add_parser("extract", help="Extract one or more pages into cache.")
    extract_parser.add_argument("pdf_path", help="Path to the source PDF.")
    extract_parser.add_argument(
        "page_spec",
        help="1-based page selection, for example 42, 42,43,44, or 42-44.",
    )
    extract_parser.add_argument(
        "--session",
        default=DEFAULT_SESSION,
        help="Cache session key. Keeps one active page selection per session.",
    )

    cleanup_parser = subparsers.add_parser("cleanup", help="Delete the current cached page.")
    cleanup_parser.add_argument(
        "--session",
        default=DEFAULT_SESSION,
        help="Cache session key to remove.",
    )

    status_parser = subparsers.add_parser("status", help="Show current cache state.")
    status_parser.add_argument(
        "--session",
        default=DEFAULT_SESSION,
        help="Cache session key to inspect.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    cache_root = Path(args.cache_root).resolve()

    if args.command == "extract":
        result = extract_pages(
            cache_root=cache_root,
            session=args.session,
            pdf_path=Path(args.pdf_path),
            page_spec=args.page_spec,
        )
    elif args.command == "cleanup":
        result = cleanup_session(cache_root=cache_root, session=args.session)
        result["action"] = "cleanup"
    else:
        result = status_session(cache_root=cache_root, session=args.session)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
