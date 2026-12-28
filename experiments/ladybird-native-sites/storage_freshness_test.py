import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from storage_freshness import SOURCE_NAMES, sha, storage_worker_candidate, validate_storage_freshness


class StorageFreshnessTests(unittest.TestCase):
    def test_worker_image_requires_the_matching_storage_manifest(self):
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
                artifacts[name] = sha(path)
            base_manifest = base / "build.json"
            base_manifest.write_text(json.dumps({"artifacts": artifacts}))
            storage_manifest = stage / "browser-storage-build.json"
            storage_manifest.write_text(json.dumps({
                "base_manifest": str(base_manifest),
                "base_manifest_sha256": sha(base_manifest),
                "base_artifacts": artifacts,
            }))
            image = stage / "ladybird_mobile_worker_candidate.elf"
            image.write_bytes(b"worker and storage")
            candidate = {
                "artifact": str(image), "target": "mobile",
                "linked_candidate": True, "encrypted_storage": True,
                "sha256": sha(image), "base_build_manifest_sha256": sha(base_manifest),
                "storage_manifest_sha256": sha(storage_manifest),
            }
            (stage / "worker-agent-mobile-storage-candidate.json").write_text(json.dumps(candidate))
            self.assertEqual(storage_worker_candidate(stage, base, "mobile"), (image, candidate))
            storage_manifest.write_text(storage_manifest.read_text() + "\n")
            with self.assertRaisesRegex(ValueError, "stale or incompatible"):
                storage_worker_candidate(stage, base, "mobile")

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
