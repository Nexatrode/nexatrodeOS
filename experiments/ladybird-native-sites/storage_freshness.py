"""Validate that a browser-storage image was linked from the current base."""

import hashlib
import json
from pathlib import Path


SOURCE_NAMES = (
    "ladybird_desktop.elf", "ladybird_mobile.elf",
    "https-worker.elf", "https-worker-mobile.elf", "image_decoder.elf",
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_storage_freshness(stage: Path, current_base: Path) -> None:
    """Fail closed when a self-consistent storage stage predates its base."""
    manifest_path = stage / "browser-storage-build.json"
    manifest = json.loads(manifest_path.read_text())
    source_manifest = current_base / "build.json"
    if Path(manifest.get("base_manifest", "")).resolve() != source_manifest.resolve():
        raise ValueError("browser-storage stage was built from a different Ladybird stage")
    if manifest.get("base_manifest_sha256") != sha(source_manifest):
        raise ValueError("browser-storage stage is stale; rebuild it from the current Ladybird stage")
    source_artifacts = manifest.get("base_artifacts")
    base_manifest = json.loads(source_manifest.read_text())
    for name in SOURCE_NAMES:
        current = base_manifest.get("artifacts", {}).get(name)
        if not current or current != sha(current_base / name):
            raise ValueError(f"current Ladybird stage has a stale or missing artifact: {name}")
        if not isinstance(source_artifacts, dict) or source_artifacts.get(name) != current:
            raise ValueError(f"browser-storage stage has a stale source artifact: {name}")


def storage_worker_candidate(stage: Path, current_base: Path, target: str) -> tuple[Path, dict]:
    """Verify the worker-enabled counterpart to this exact storage profile."""
    validate_storage_freshness(stage, current_base)
    if target not in ("desktop", "mobile"):
        raise ValueError("invalid Ladybird worker platform")
    manifest_path = stage / f"worker-agent-{target}-storage-candidate.json"
    candidate = json.loads(manifest_path.read_text())
    image = stage / f"ladybird_{target}_worker_candidate.elf"
    if (candidate.get("target") != target or candidate.get("encrypted_storage") is not True
            or candidate.get("linked_candidate") is not True
            or candidate.get("base_build_manifest_sha256") != sha(current_base / "build.json")
            or candidate.get("storage_manifest_sha256") != sha(stage / "browser-storage-build.json")
            or Path(candidate.get("artifact", "")).resolve() != image.resolve()
            or not image.resolve().is_relative_to(stage.resolve())
            or candidate.get("sha256") != sha(image)):
        raise ValueError("stale or incompatible Ladybird worker-enabled storage candidate")
    return image, candidate
