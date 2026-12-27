import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from storage_freshness import SOURCE_NAMES, validate_storage_freshness


class StorageFreshnessTests(unittest.TestCase):
    def test_accepts_stage_linked_from_current_base(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            base = root / "base"
            stage = root / "storage"
            base.mkdir()
            stage.mkdir()
            artifacts = {}
            for name in SOURCE_NAMES:
                path = base / name
                path.write_bytes(name.encode())
                artifacts[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            source_manifest = base / "build.json"
            source_manifest.write_text(json.dumps({"artifacts": artifacts}))
            manifest = {
                "base_manifest": str(source_manifest),
                "base_manifest_sha256": hashlib.sha256(source_manifest.read_bytes()).hexdigest(),
                "base_artifacts": artifacts,
            }
            (stage / "browser-storage-build.json").write_text(json.dumps(manifest))
            validate_storage_freshness(stage, base)

    def test_rejects_stage_after_base_artifact_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            base = root / "base"
            stage = root / "storage"
            base.mkdir()
            stage.mkdir()
            artifacts = {}
            for name in SOURCE_NAMES:
                path = base / name
                path.write_bytes(name.encode())
                artifacts[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            source_manifest = base / "build.json"
            source_manifest.write_text(json.dumps({"artifacts": artifacts}))
            manifest = {
                "base_manifest": str(source_manifest),
                "base_manifest_sha256": hashlib.sha256(source_manifest.read_bytes()).hexdigest(),
                "base_artifacts": artifacts,
            }
            (stage / "browser-storage-build.json").write_text(json.dumps(manifest))
            (base / "ladybird_desktop.elf").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "stale"):
                validate_storage_freshness(stage, base)


if __name__ == "__main__":
    unittest.main()
