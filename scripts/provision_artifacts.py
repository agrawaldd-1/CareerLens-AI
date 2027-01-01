"""Provision versioned model artifacts on ephemeral hosts (e.g. Render) with SHA-256 and atomic install."""

import hashlib
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def provision_from_zip(zip_path: str, artifacts_dir: str, expected_sha256: str, profile: str = "lightweight") -> None:
    """Verify ZIP SHA-256, stage safely, validate manifest/checksums, and atomically install."""
    actual_sha = sha256_file(zip_path).lower()
    if actual_sha != expected_sha256.lower():
        raise RuntimeError(f"Artifact ZIP SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}")

    parent_dir = os.path.dirname(os.path.abspath(artifacts_dir))
    os.makedirs(parent_dir, exist_ok=True)
    staging_dir = tempfile.mkdtemp(prefix="careerlens_stage_", dir=parent_dir)

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                raise RuntimeError(f"Corrupted ZIP entry detected: {bad}")
            for info in zf.infolist():
                norm = info.filename.replace("\\", "/")
                if norm.startswith("/") or ".." in norm.split("/"):
                    raise RuntimeError(f"Unsafe path in artifact ZIP: {info.filename}")
            zf.extractall(staging_dir)

        from app.ml.artifact_manager import ArtifactManager

        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=staging_dir, profile=profile)
        if not mgr.artifacts_loaded or not mgr.manifest_verified:
            raise RuntimeError(f"Staged artifact validation failed: {mgr.unavailable_reason}")

        backup_dir = None
        if os.path.exists(artifacts_dir):
            backup_dir = tempfile.mkdtemp(prefix="careerlens_bak_", dir=parent_dir)
            shutil.rmtree(backup_dir)
            os.replace(artifacts_dir, backup_dir)

        try:
            os.replace(staging_dir, artifacts_dir)
        except Exception:
            if backup_dir and os.path.exists(backup_dir) and not os.path.exists(artifacts_dir):
                os.replace(backup_dir, artifacts_dir)
            raise
        finally:
            if backup_dir and os.path.exists(backup_dir):
                shutil.rmtree(backup_dir, ignore_errors=True)
    finally:
        if os.path.exists(staging_dir):
            shutil.rmtree(staging_dir, ignore_errors=True)


def main() -> int:
    artifacts_dir = os.path.abspath(os.getenv("ARTIFACTS_DIR", "./artifacts_lightweight"))
    manifest_path = os.path.join(artifacts_dir, "manifest.json")
    if os.path.exists(manifest_path):
        print(f"Artifacts already present at {artifacts_dir}; skipping download.")
        return 0

    url = os.getenv("ARTIFACTS_DOWNLOAD_URL", "").strip()
    expected_sha = os.getenv("ARTIFACTS_ZIP_SHA256", "").strip().lower()
    profile = os.getenv("INFERENCE_PROFILE", "lightweight").strip().lower()
    if not url or not expected_sha:
        print("ARTIFACTS_DOWNLOAD_URL or ARTIFACTS_ZIP_SHA256 not set; skipping provisioning.")
        return 0

    fd, tmp_zip = tempfile.mkstemp(prefix="careerlens_dl_", suffix=".zip")
    os.close(fd)
    try:
        # Never log private download URL
        print("Downloading versioned artifact bundle (URL redacted)...")
        urllib.request.urlretrieve(url, tmp_zip)
        provision_from_zip(tmp_zip, artifacts_dir, expected_sha, profile=profile)
        print(f"Provisioned and verified artifacts into {artifacts_dir}.")
        return 0
    finally:
        if os.path.exists(tmp_zip):
            os.remove(tmp_zip)


if __name__ == "__main__":
    raise SystemExit(main())
