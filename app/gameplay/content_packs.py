"""Content-pack manifests, dependency checks and version compatibility."""
from __future__ import annotations
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import PurePosixPath
from typing import Mapping, Iterable
import json

@dataclass(frozen=True)
class PackAsset:
    path: str
    digest: str
    size_bytes: int
    media_type: str = "application/json"

    def validate(self) -> list[str]:
        issues = []
        candidate = PurePosixPath(self.path)
        if candidate.is_absolute() or ".." in candidate.parts:
            issues.append("asset_path_outside_pack")
        if self.size_bytes < 0:
            issues.append("negative_asset_size")
        if len(self.digest) != 64 or any(char not in "0123456789abcdef" for char in self.digest.lower()):
            issues.append("invalid_sha256")
        return issues

@dataclass(frozen=True)
class ContentPack:
    pack_id: str
    version: str
    minimum_app_version: str
    assets: tuple[PackAsset, ...]
    dependencies: tuple[str, ...] = ()
    metadata: Mapping[str, str] = field(default_factory=dict)

    def validate(self) -> list[str]:
        issues = []
        if not self.pack_id or not self.version:
            issues.append("missing_identity")
        paths = [asset.path for asset in self.assets]
        if len(paths) != len(set(paths)):
            issues.append("duplicate_asset_path")
        for asset in self.assets:
            issues.extend(f"{asset.path}:{issue}" for issue in asset.validate())
        if self.pack_id in self.dependencies:
            issues.append("self_dependency")
        return issues

    def manifest_digest(self) -> str:
        data = {
            "pack_id": self.pack_id,
            "version": self.version,
            "minimum_app_version": self.minimum_app_version,
            "assets": [asset.__dict__ for asset in sorted(self.assets, key=lambda item: item.path)],
            "dependencies": sorted(self.dependencies),
        }
        return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

class PackRegistry:
    def __init__(self) -> None:
        self._packs: dict[str, ContentPack] = {}

    def register(self, pack: ContentPack) -> None:
        issues = pack.validate()
        if issues:
            raise ValueError(", ".join(issues))
        self._packs[pack.pack_id] = pack

    def resolve_dependencies(self, pack_id: str) -> list[ContentPack]:
        if pack_id not in self._packs:
            raise KeyError(pack_id)
        ordered: list[ContentPack] = []
        visiting: set[str] = set()
        visited: set[str] = set()
        def visit(current: str) -> None:
            if current in visiting:
                raise ValueError("Content pack dependency cycle")
            if current in visited:
                return
            pack = self._packs.get(current)
            if pack is None:
                raise LookupError(f"Missing dependency: {current}")
            visiting.add(current)
            for dependency in pack.dependencies:
                visit(dependency)
            visiting.remove(current)
            visited.add(current)
            ordered.append(pack)
        visit(pack_id)
        return ordered

    def list_packs(self) -> list[ContentPack]:
        return sorted(self._packs.values(), key=lambda item: item.pack_id)
