"""Manifest validation and safe inspection for offline puzzle packs."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import PurePosixPath
from typing import Mapping, Iterable
import json
import zipfile


@dataclass(frozen=True)
class PackFile:
    path: str
    size: int
    checksum: str


@dataclass(frozen=True)
class PackManifest:
    pack_id: str
    title: str
    version: str
    locale: str
    files: tuple[PackFile, ...]


def _valid_relative_path(value: str) -> bool:
    if not isinstance(value, str):
        return False
    path = PurePosixPath(value)
    return (
        bool(value)
        and "\\x00" not in value
        and ":" not in value
        and not path.is_absolute()
        and ".." not in path.parts
        and "\\\\" not in value
    )

def parse_manifest(payload: Mapping) -> PackManifest:
    if not isinstance(payload, Mapping):
        raise ValueError("manifest must be an object")
    required = ("pack_id", "title", "version", "locale", "files")
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError("missing manifest fields: " + ", ".join(missing))
    files = payload["files"]
    if not isinstance(files, list) or not files:
        raise ValueError("manifest files must be a non-empty list")
    parsed: list[PackFile] = []
    seen: set[str] = set()
    for item in files:
        if not isinstance(item, Mapping):
            raise ValueError("file entries must be objects")
        path = str(item.get("path", ""))
        if not _valid_relative_path(path):
            raise ValueError(f"unsafe pack path: {path}")
        if path in seen:
            raise ValueError(f"duplicate pack path: {path}")
        seen.add(path)
        size = item.get("size")
        checksum = str(item.get("sha256", ""))
        if not isinstance(size, int) or size < 0:
            raise ValueError(f"invalid file size: {path}")
        if len(checksum) != 64 or any(ch not in "0123456789abcdef" for ch in checksum.lower()):
            raise ValueError(f"invalid SHA-256 checksum: {path}")
        parsed.append(PackFile(path, size, checksum.lower()))
    return PackManifest(
        pack_id=str(payload["pack_id"]),
        title=str(payload["title"]),
        version=str(payload["version"]),
        locale=str(payload["locale"]),
        files=tuple(parsed),
    )


def inspect_archive(archive_path: str, max_files: int = 500, max_total_size: int = 20_000_000) -> dict:
    """Inspect ZIP metadata without extracting; reject traversal and oversized archives."""
    with zipfile.ZipFile(archive_path) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        if len(infos) > max_files:
            raise ValueError("archive contains too many files")
        total = sum(info.file_size for info in infos)
        if total > max_total_size:
            raise ValueError("archive expands beyond the allowed size")
        unsafe = [info.filename for info in infos if not _valid_relative_path(info.filename)]
        if unsafe:
            raise ValueError("archive contains unsafe paths")
        return {
            "file_count": len(infos),
            "uncompressed_bytes": total,
            "compressed_bytes": sum(info.compress_size for info in infos),
            "paths": sorted(info.filename for info in infos),
        }


def verify_pack_files(manifest: PackManifest, contents: Mapping[str, bytes]) -> list[str]:
    errors: list[str] = []
    expected = {item.path: item for item in manifest.files}
    if set(contents) != set(expected):
        errors.append("archive file list does not match manifest")
    for path, spec in expected.items():
        data = contents.get(path)
        if data is None:
            continue
        if len(data) != spec.size:
            errors.append(f"size mismatch: {path}")
        if sha256(data).hexdigest() != spec.checksum:
            errors.append(f"checksum mismatch: {path}")
    return errors


def build_manifest(pack_id: str, title: str, version: str, locale: str,
                   contents: Mapping[str, bytes]) -> dict:
    entries = []
    for path, data in sorted(contents.items()):
        if not _valid_relative_path(path):
            raise ValueError(f"unsafe pack path: {path}")
        entries.append({"path": path, "size": len(data), "sha256": sha256(data).hexdigest()})
    manifest = {"pack_id": pack_id, "title": title, "version": version,
                "locale": locale, "files": entries}
    parse_manifest(manifest)
    return manifest
