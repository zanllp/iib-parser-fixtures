from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

SCHEMA_VERSION = 1
IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".bmp"})
REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURES = REPO_ROOT / "fixtures" / "images"
DEFAULT_BASELINE = REPO_ROOT / "baseline" / "iib-main.json"


class BaselineError(RuntimeError):
    pass


def _run_git(iib_root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(iib_root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise BaselineError(f"git {' '.join(args)} failed: {detail}")
    return proc.stdout.strip()


def source_metadata(iib_root: Path, ref: str, allow_dirty: bool) -> dict[str, Any]:
    iib_root = iib_root.resolve()
    head = _run_git(iib_root, "rev-parse", "HEAD")
    target = _run_git(iib_root, "rev-parse", f"{ref}^{{commit}}")
    dirty_status = _run_git(iib_root, "status", "--porcelain", "--untracked-files=no")
    try:
        remote = _run_git(iib_root, "config", "--get", "remote.origin.url")
    except BaselineError:
        remote = ""

    if head != target:
        raise BaselineError(
            f"HEAD {head[:12]} does not match --ref {ref} ({target[:12]}). "
            "Check out the requested main revision in a clean worktree first."
        )
    if dirty_status and not allow_dirty:
        raise BaselineError(
            "IIB worktree has tracked modifications. Generate against a clean main worktree "
            "or pass --allow-dirty for a non-canonical local JSON."
        )

    return {
        "repository": remote,
        "ref": ref,
        "commit": target,
        "worktree_dirty": bool(dirty_status),
    }


def load_parser(iib_root: Path) -> Callable[[str], Any]:
    iib_root = iib_root.resolve()
    if not (iib_root / "scripts" / "iib" / "parsers" / "index.py").is_file():
        raise BaselineError(f"Not an IIB source tree: {iib_root}")

    sys.path.insert(0, str(iib_root))
    for module_name in list(sys.modules):
        if module_name == "scripts" or module_name.startswith("scripts."):
            del sys.modules[module_name]

    os.environ["IIB_ENABLE_SD_WEBUI_STEALTH_PARSER"] = "false"
    os.environ["IIB_COMFYUI_EXTRACT_ALL_PROMPTS"] = "false"

    from scripts.iib.parsers import index as parser_index

    parser_index.plugin_insts.clear()
    return parser_index.parse_image_info


def _to_jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, dict):
        return {str(key): _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_to_jsonable(item) for item in value]
    return str(value)


def sanitize_error(exc: BaseException, fixtures_root: Path, iib_root: Path) -> str:
    text = f"{type(exc).__name__}: {exc}"
    replacements = (
        (str(iib_root.resolve()), "<iib-root>"),
        (str(fixtures_root.resolve()), "<fixtures>"),
        (iib_root.resolve().as_posix(), "<iib-root>"),
        (fixtures_root.resolve().as_posix(), "<fixtures>"),
    )
    for old, new in replacements:
        text = text.replace(old, new)
    text = re.sub(r"(?i)[A-Z]:\\Users\\[^\r\n'\"]+", "<local-path>", text)
    text = re.sub(r"/(?:Users|home)/[^\s'\"]+", "<local-path>", text)
    return text


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def discover_images(fixtures_root: Path) -> list[Path]:
    fixtures_root = fixtures_root.resolve()
    if not fixtures_root.is_dir():
        raise BaselineError(f"Fixtures directory does not exist: {fixtures_root}")
    return sorted(
        path
        for path in fixtures_root.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def _source_identifier(meta: dict[str, Any]) -> str | None:
    for key, value in meta.items():
        if key.lower() == "source identifier":
            return str(value)
    return None


def collect_results(
    fixtures_root: Path,
    parse_image_info: Callable[[str], Any],
    iib_root: Path,
) -> dict[str, Any]:
    from PIL import Image

    fixtures_root = fixtures_root.resolve()
    iib_root = iib_root.resolve()
    fixtures: dict[str, Any] = {}

    for image_path in discover_images(fixtures_root):
        relative_path = image_path.relative_to(fixtures_root).as_posix()
        entry: dict[str, Any] = {
            "sha256": _sha256(image_path),
            "bytes": image_path.stat().st_size,
        }
        try:
            with Image.open(image_path) as image:
                entry["format"] = image.format
                entry["width"], entry["height"] = image.size
        except Exception as exc:
            entry["format"] = None
            entry["width"] = None
            entry["height"] = None
            entry["result"] = {
                "error": sanitize_error(exc, fixtures_root, iib_root),
            }
            fixtures[relative_path] = entry
            print(f"[error] {relative_path}", flush=True)
            continue

        try:
            info = parse_image_info(str(image_path))
            meta = _to_jsonable(info.params.meta or {})
            entry["result"] = {
                "source_identifier": _source_identifier(meta),
                "meta": meta,
                "pos_prompt": _to_jsonable(info.params.pos_prompt or []),
                "extra": _to_jsonable(info.params.extra or {}),
                "raw_info": _to_jsonable(info.raw_info or ""),
            }
            print(f"[done] {relative_path}", flush=True)
        except Exception as exc:
            entry["result"] = {
                "error": sanitize_error(exc, fixtures_root, iib_root),
            }
            print(f"[error] {relative_path}", flush=True)

        fixtures[relative_path] = entry

    return fixtures


def _environment() -> dict[str, Any]:
    import PIL

    try:
        import pillow_avif

        pillow_avif_version = getattr(pillow_avif, "__version__", "unknown")
    except Exception:
        pillow_avif_version = None

    return {
        "python": platform.python_version(),
        "pillow": PIL.__version__,
        "pillow_avif_plugin": pillow_avif_version,
    }


def build_json(iib_root: Path, fixtures_root: Path, ref: str, allow_dirty: bool) -> dict[str, Any]:
    source = source_metadata(iib_root, ref, allow_dirty)
    parse_image_info = load_parser(iib_root)
    fixtures = collect_results(fixtures_root, parse_image_info, iib_root)
    return {
        "schema_version": SCHEMA_VERSION,
        "iib": source,
        "environment": _environment(),
        "parser_options": {
            "include_plugins": False,
            "stealth_parser": False,
            "extract_all_comfyui_prompts": False,
        },
        "fixture_count": len(fixtures),
        "fixtures": fixtures,
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iib-parser-fixtures",
        description="Recursively parse an image directory with IIB and write one JSON file.",
    )
    parser.add_argument("--iib-root", required=True, help="Path to the IIB source checkout.")
    parser.add_argument("--fixtures", default=str(DEFAULT_FIXTURES), help="Recursive image directory.")
    parser.add_argument("--output", default=str(DEFAULT_BASELINE), help="JSON output path.")
    parser.add_argument("--ref", default="origin/main", help="IIB ref that must match checked-out HEAD.")
    parser.add_argument("--allow-dirty", action="store_true", help="Allow tracked modifications (non-canonical).")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = build_json(
            Path(args.iib_root),
            Path(args.fixtures),
            args.ref,
            args.allow_dirty,
        )
        output = Path(args.output)
        write_json(output, payload)
        print(f"Wrote {output} with {payload['fixture_count']} fixtures")
        print(
            f"IIB {payload['iib']['ref']} @ {payload['iib']['commit']} "
            f"(dirty={payload['iib']['worktree_dirty']})"
        )
        return 0
    except BaselineError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
