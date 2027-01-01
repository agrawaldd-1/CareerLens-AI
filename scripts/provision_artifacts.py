"""Provision versioned model artifacts on ephemeral hosts (e.g. Render) with SHA-256 and atomic install."""

import hashlib
import os
import shutil
import sys
import tempfile
import time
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


def download_with_retries(url: str, dest_path: str, timeout_sec: int = 60, max_attempts: int = 3) -> None:
    """Download artifact archive with bounded timeout and retries without logging URL."""
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "CareerLensAI-Provisioner/1.3"})
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp, open(dest_path, "wb") as out:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out.write(chunk)
            return
        except Exception as exc:
            last_exc = exc
            if attempt < max_attempts:
                time.sleep(2 ** (attempt - 1))
    raise RuntimeError(f"Artifact download failed after {max_attempts} attempts: {type(last_exc).__name__}")


def main() -> int:
    artifacts_dir = os.path.abspath(os.getenv("ARTIFACTS_DIR", "./artifacts_lightweight"))
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    profile = os.getenv("INFERENCE_PROFILE", "lightweight").strip().lower()
    manifest_path = os.path.join(artifacts_dir, "manifest.json")
    if os.path.exists(manifest_path):
        from app.ml.artifact_manager import ArtifactManager

        mgr = ArtifactManager()
        mgr.load_artifacts(artifacts_dir=artifacts_dir, profile=profile)
        if mgr.artifacts_loaded and mgr.manifest_verified:
            print(f"Verified artifacts already present at {artifacts_dir}; skipping download.")
            return 0
        print(f"Existing artifacts at {artifacts_dir} failed verification ({mgr.unavailable_reason}); re-provisioning...")

    url = os.getenv("ARTIFACTS_DOWNLOAD_URL", "").strip()
    expected_sha = os.getenv("ARTIFACTS_ZIP_SHA256", "").strip().lower()
    if not url or not expected_sha:
        if app_env == "production":
            print("ERROR: ARTIFACTS_DOWNLOAD_URL and ARTIFACTS_ZIP_SHA256 are required in production.")
            return 1
        print("ARTIFACTS_DOWNLOAD_URL or ARTIFACTS_ZIP_SHA256 not set; skipping provisioning.")
        return 0

    fd, tmp_zip = tempfile.mkstemp(prefix="careerlens_dl_", suffix=".zip")
    os.close(fd)
    try:
        # Never log private download URL
        print("Downloading versioned artifact bundle (URL redacted)...")
        download_with_retries(url, tmp_zip, timeout_sec=60, max_attempts=3)
        provision_from_zip(tmp_zip, artifacts_dir, expected_sha, profile=profile)
        print(f"Provisioned and verified artifacts into {artifacts_dir}.")
        return 0
    finally:
        if os.path.exists(tmp_zip):
            os.remove(tmp_zip)


if __name__ == "__main__":
    raise SystemExit(main())
